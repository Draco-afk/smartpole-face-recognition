"""Face quality checks for the watchlist scan, with OpenCV's YuNet face detector.

YuNet only decides whether a frame is good enough to enrol. The face vector itself is still made by the
team's YOLO + ArcFace in ai_pipeline.py, so enrolment and recognition crop faces the same way.
"""
import math
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "face_detection_yunet_2023mar.onnx"
SCORE_MIN = 0.8          # YuNet confidence for counting a face
MIN_FACE_PX = 112        # ArcFace input size: smaller faces lose detail
MAX_NOSE_OFFSET = 0.15   # nose distance from the eyes' midpoint, as a share of the eye distance
MAX_TILT_DEG = 15
BRIGHT_MIN, BRIGHT_MAX = 60, 200
SHARP_MIN = 40.0         # variance of the Laplacian on the face
CHECK_SIZE = 640         # longest side judged; the scan already sends 640 px frames

NO_FACE = "ไม่พบใบหน้า ให้หันหน้าเข้ากล้อง"
MANY_FACES = "พบมากกว่าหนึ่งใบหน้า ให้มีคนเดียวในกล้อง"
NOT_IMAGE = "ไฟล์นี้ไม่ใช่ภาพ"


class FaceModelMissing(Exception):
    """backend/models/face_detection_yunet_2023mar.onnx has not been downloaded."""


@dataclass
class Verdict:
    ok: bool
    reason: str
    sharpness: float = 0.0


@lru_cache(maxsize=1)
def load_detector():
    if not MODEL_PATH.exists():
        raise FaceModelMissing(str(MODEL_PATH))
    # OpenCV cannot open files under the project's Thai folder name on Windows, so load the bytes instead
    data = np.frombuffer(MODEL_PATH.read_bytes(), np.uint8)
    return cv2.FaceDetectorYN.create("onnx", data, np.empty(0, np.uint8), (320, 320), SCORE_MIN)


_detector_lock = threading.Lock()  # one YuNet instance: setInputSize + detect must not interleave between requests


def detect(img_bgr: np.ndarray) -> np.ndarray:
    """YuNet detections, one row per face: x, y, w, h, right eye, left eye, nose, 2 mouth corners, score."""
    det = load_detector()
    h, w = img_bgr.shape[:2]
    with _detector_lock:
        det.setInputSize((w, h))
        _, found = det.detect(img_bgr)
    return found if found is not None else np.empty((0, 15), np.float32)


def judge(rows: np.ndarray, gray: np.ndarray) -> Verdict:
    """Is this frame good enough to enrol? The first failed rule is the message the person sees."""
    if len(rows) == 0:
        return Verdict(False, NO_FACE)
    rows = rows[rows[:, 2] >= rows[:, 2].max() / 3]  # small false boxes beside the main face are not people
    if len(rows) > 1:
        return Verdict(False, MANY_FACES)
    x, y, w, h = rows[0][:4]
    img_h, img_w = gray.shape[:2]
    if x < 0 or y < 0 or x + w > img_w or y + h > img_h:
        return Verdict(False, "ขยับให้ใบหน้าอยู่กลางกรอบ")
    if w < MIN_FACE_PX:
        return Verdict(False, "ขยับเข้าใกล้กล้องอีกนิด")
    (rx, ry), (lx, ly), (nx, _) = rows[0][4:6], rows[0][6:8], rows[0][8:10]
    eye_dist = math.hypot(lx - rx, ly - ry) or 1.0
    tilt = math.degrees(math.atan2(abs(ly - ry), abs(lx - rx)))
    if abs(nx - (rx + lx) / 2) > MAX_NOSE_OFFSET * eye_dist or tilt > MAX_TILT_DEG:
        return Verdict(False, "หันหน้าตรงเข้ากล้อง")
    face = gray[int(y):int(y + h), int(x):int(x + w)]
    brightness = float(face.mean())
    if brightness < BRIGHT_MIN:
        return Verdict(False, "แสงน้อยเกินไป")
    if brightness > BRIGHT_MAX:
        return Verdict(False, "แสงจ้าเกินไป")
    sharpness = float(cv2.Laplacian(face, cv2.CV_64F).var())
    if sharpness < SHARP_MIN:
        return Verdict(False, "ภาพเบลอ อยู่นิ่งๆ สักครู่", sharpness)
    return Verdict(True, "ภาพนี้ใช้ได้", sharpness)


def check_jpeg(data: bytes) -> Verdict:
    """Decode an uploaded image and judge it. Raises FaceModelMissing when YuNet is not downloaded."""
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data else None
    if img is None:
        return Verdict(False, NOT_IMAGE)
    scale = CHECK_SIZE / max(img.shape[:2])
    if scale < 1:  # YuNet misses faces wider than ~300-400 px, so judge phone photos at scan size
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return judge(detect(img), cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))


def face_boxes(img_bgr: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Face boxes (x, y, w, h) for the webcam demo."""
    return [tuple(int(v) for v in r[:4]) for r in detect(img_bgr)]
