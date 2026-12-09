"""Real AI pipeline for one camera (replaces simulator.py for that camera).

  camera/video -> YOLO face detector (trained by the team) -> ByteTrack
     -> virtual-line counting            -> POST /api/ingest/count
     -> ArcFace embedding (MobileFaceNet) -> POST /api/ingest/face   (server does cosine matching)
     -> annotated frame                   -> POST /api/ingest/frame  (live view)
  It also enrols watchlist persons whose photo was uploaded in the web app.

Run with the training environment (needs torch + ultralytics + onnxruntime):
  C:\\Users\\user\\smartpole-train\\.venv\\Scripts\\python ai_pipeline.py --source 0 --camera 1 --direction in
  --source can be a webcam index, a video file or an RTSP URL.
"""
import argparse
import time
from pathlib import Path

import cv2
import httpx
import numpy as np
import onnxruntime as ort
from ultralytics import YOLO

from app.config import PIPELINE_API_KEY
from pipeline_client import SmartPoleClient, average_embedding

MODELS = Path(__file__).parent / "models"
COLORS = {"unknown": (140, 214, 64), "blacklist": (70, 40, 232), "vip": (60, 190, 242)}  # BGR
MIN_FACE = 56          # px: smaller faces are tracked and counted but not sent for recognition
RECOG_EVERY = 8        # frames between recognition attempts for a track that has not matched yet
RECOG_TRIES = 4


class FaceEmbedder:
    """ArcFace-trained MobileFaceNet (InsightFace w600k_mbf): 112x112 face -> 512-d unit vector."""

    def __init__(self, path: Path):
        self.sess = ort.InferenceSession(path.read_bytes(), providers=["CPUExecutionProvider"])
        self.inp = self.sess.get_inputs()[0].name

    def __call__(self, face_bgr: np.ndarray) -> np.ndarray:
        img = cv2.resize(face_bgr, (112, 112), interpolation=cv2.INTER_AREA)
        blob = ((cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) - 127.5) / 127.5).transpose(2, 0, 1)[None]
        v = self.sess.run(None, {self.inp: blob})[0][0]
        return v / (np.linalg.norm(v) + 1e-9)


def square_crop(frame: np.ndarray, box, margin: float = 0.15) -> np.ndarray:
    """Square crop centred on the face box (the embedder expects a roughly centred face)."""
    x1, y1, x2, y2 = box
    cx, cy, half = (x1 + x2) / 2, (y1 + y2) / 2, max(x2 - x1, y2 - y1) * (1 + margin) / 2
    h, w = frame.shape[:2]
    xa, ya, xb, yb = int(max(0, cx - half)), int(max(0, cy - half)), int(min(w, cx + half)), int(min(h, cy + half))
    return frame[ya:yb, xa:xb]


def embed_image(url: str, detector: YOLO, embed: FaceEmbedder):
    """ArcFace vector of the biggest face in one watchlist image, or None when YOLO finds no face."""
    raw = httpx.get(url, timeout=10).content
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    boxes = detector.predict(img, conf=0.4, verbose=False)[0].boxes.xyxy.cpu().numpy() if img is not None else []
    if len(boxes) == 0:
        return None
    biggest = max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
    return embed(square_crop(img, biggest))


def enrol_pending(sp: SmartPoleClient, base_url: str, detector: YOLO, embed: FaceEmbedder, skipped: set):
    """Create one face vector per watchlist person whose images have none yet: the average over a live scan's
    frames (or the single uploaded photo). skipped holds (person, photo) pairs, so a re-scan is tried again."""
    for p in sp.pending_enrolment():
        key = (p["person_id"], p["photo_url"])
        if key in skipped:
            continue
        urls = p.get("photo_urls") or [p["photo_url"]]
        vectors = [v for v in (embed_image(base_url + u, detector, embed) for u in urls) if v is not None]
        if not vectors:
            print(f"[enrol] person {p['person_id']}: no face found in the uploaded images, skipped", flush=True)
            skipped.add(key)
            continue
        sp.enroll(p["person_id"], average_embedding(vectors), image_path=urls[0])
        print(f"[enrol] person {p['person_id']}: face vector from {len(vectors)} images", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="0", help="webcam index, video file or RTSP URL")
    ap.add_argument("--camera", type=int, default=1, help="camera_id in the web app")
    ap.add_argument("--direction", choices=["in", "out"], default="in")
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--line", type=float, default=0.55, help="virtual line position (fraction of frame height)")
    ap.add_argument("--conf", type=float, default=0.4)
    ap.add_argument("--loop", action="store_true", help="restart a video file when it ends")
    ap.add_argument("--max-frames", type=int, default=0, help="stop after N frames (0 = run until Ctrl+C)")
    args = ap.parse_args()

    sp = SmartPoleClient(args.url, PIPELINE_API_KEY)
    detector = YOLO(str(MODELS / "face_yolov8n.pt"))
    enrol_detector = YOLO(str(MODELS / "face_yolov8n.pt"))  # separate instance so enrolment never resets the tracker
    embed = FaceEmbedder(MODELS / "arcface_w600k_mbf.onnx")
    categories = {p["person_id"]: p["category"] for p in sp.http.get("/api/ingest/watchlist").json()}

    src = int(args.source) if args.source.isdigit() else args.source
    cap = cv2.VideoCapture(src, cv2.CAP_DSHOW) if isinstance(src, int) else cv2.VideoCapture(src)
    if not cap.isOpened():
        raise SystemExit(f"เปิดแหล่งภาพไม่ได้: {args.source}")
    print(f"AI pipeline เริ่มทำงาน | กล้อง {args.camera} ({args.direction}) | แหล่งภาพ {args.source} | กด Ctrl+C เพื่อหยุด", flush=True)

    tracks: dict[int, dict] = {}   # track_id -> state
    counted = 0
    frame_no, last_beat, last_enrol, skipped = 0, 0.0, 0.0, set()
    t_fps, fps = time.time(), 0.0

    while True:
        ok, frame = cap.read()
        if not ok:
            if args.loop and not isinstance(src, int):
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                tracks.clear()
                continue
            break
        frame_no += 1
        if frame.shape[1] > 960:
            frame = cv2.resize(frame, (960, int(frame.shape[0] * 960 / frame.shape[1])))
        h, w = frame.shape[:2]
        line_y = int(h * args.line)

        res = detector.track(frame, persist=True, tracker="bytetrack.yaml", conf=args.conf, verbose=False)[0]
        boxes = res.boxes.xyxy.cpu().numpy() if res.boxes is not None else []
        ids = res.boxes.id.int().cpu().tolist() if res.boxes is not None and res.boxes.id is not None else []
        annotated = frame.copy()
        for x in range(0, w, 22):
            cv2.line(annotated, (x, line_y), (x + 12, line_y), (80, 60, 232), 2)

        now = time.time()
        for box, tid in zip(boxes, ids):
            t = tracks.setdefault(tid, {"side": None, "counted": False, "status": "unknown", "label": "", "tries": 0, "next": 0, "seen": 0})
            t["seen"] += 1
            t["last"] = frame_no
            x1, y1, x2, y2 = (int(v) for v in box)
            cy = (y1 + y2) / 2

            # 1) count when the face centre crosses the virtual line (once per track)
            side = cy > line_y
            if t["side"] is not None and side != t["side"] and not t["counted"]:
                t["counted"] = True
                counted += 1
                sp.count(args.camera, args.direction, tid)
                print(f"[นับคน] ID {tid} ข้ามเส้น -> {args.direction} (รวม {counted})", flush=True)
            t["side"] = side

            # 2) recognise: a few attempts per track until the server reports a match
            if (t["status"] == "unknown" and t["tries"] < RECOG_TRIES and t["seen"] >= 3
                    and frame_no >= t["next"] and min(x2 - x1, y2 - y1) >= MIN_FACE):
                t["tries"] += 1
                t["next"] = frame_no + RECOG_EVERY
                crop = square_crop(frame, (x1, y1, x2, y2))
                shot = annotated.copy()
                cv2.rectangle(shot, (x1 - 5, y1 - 5), (x2 + 5, y2 + 5), (255, 255, 255), 2)
                r = sp.face(args.camera, tid, embed(crop), crop, shot)
                if r.get("matched"):
                    t["status"] = categories.get(r["person_id"]) or "unknown"
                    t["label"] = f"{t['status'].upper()} {r['similarity']:.2f}"
                    if r.get("alert"):
                        print(f"[แจ้งเตือน] ID {tid} = {r['alert']['person']['full_name']} ความคล้าย {r['similarity']}", flush=True)
                else:
                    print(f"[ใบหน้า] ID {tid} ไม่ตรงกับรายชื่อ (similarity สูงสุด {r['similarity']})", flush=True)

            col = COLORS[t["status"]]
            label = t["label"] or f"ID {tid}"
            cv2.rectangle(annotated, (x1, y1), (x2, y2), col, 2)
            cv2.rectangle(annotated, (x1, y1 - 18), (x1 + 9 * len(label) + 8, y1), col, -1)
            cv2.putText(annotated, label, (x1 + 4, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (10, 10, 10), 1, cv2.LINE_AA)

        for tid in [k for k, v in tracks.items() if frame_no - v.get("last", frame_no) > 60]:
            del tracks[tid]

        fps = 0.9 * fps + 0.1 * (1 / max(now - t_fps, 1e-3)) if fps else 1 / max(now - t_fps, 1e-3)
        t_fps = now
        cv2.rectangle(annotated, (0, h - 26), (w, h), (0, 0, 0), -1)
        cv2.putText(annotated, f"CAM {args.camera}  {'ENTRY' if args.direction == 'in' else 'EXIT'}  YOLO+ByteTrack+ArcFace", (10, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(annotated, f"{time.strftime('%H:%M:%S')}  {fps:4.1f} FPS  COUNT {counted}", (w - 290, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (190, 230, 140), 1, cv2.LINE_AA)

        sp.frame(args.camera, annotated)
        if now - last_beat > 10:
            sp.heartbeat(args.camera)
            last_beat = now
        if now - last_enrol > 15:
            enrol_pending(sp, args.url, enrol_detector, embed, skipped)
            categories = {p["person_id"]: p["category"] for p in sp.http.get("/api/ingest/watchlist").json()}
            last_enrol = now
        if args.max_frames and frame_no >= args.max_frames:
            break

    print(f"จบการทำงาน: {frame_no} เฟรม, นับได้ {counted} คน, ความเร็วเฉลี่ยช่วงท้าย {fps:.1f} FPS", flush=True)


if __name__ == "__main__":
    main()
