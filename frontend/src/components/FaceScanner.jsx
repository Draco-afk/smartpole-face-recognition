import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { SCAN_NEED, cameraErrorMessage, createCollector, stopStream } from "../faceScan";

const CHECK_EVERY_MS = 350;
const FRAME_WIDTH = 640;

/** One camera frame as a JPEG, at most 640 px wide (not mirrored: the server sees the real face). */
function grab(video, canvas) {
  const scale = Math.min(1, FRAME_WIDTH / video.videoWidth);
  canvas.width = Math.round(video.videoWidth * scale);
  canvas.height = Math.round(video.videoHeight * scale);
  canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.9));
}

/**
 * Live face scan: the server judges a frame every ~350 ms (one check at a time),
 * and the first 5 that pass are handed to onDone as JPEG blobs.
 */
export default function FaceScanner({ onDone, onCancel }) {
  const videoRef = useRef(null);
  const doneRef = useRef(onDone);
  doneRef.current = onDone;
  const [attempt, setAttempt] = useState(0);
  const [error, setError] = useState("");
  const [hint, setHint] = useState("กำลังเปิดกล้อง…");
  const [good, setGood] = useState(false);
  const [count, setCount] = useState(0);

  useEffect(() => {
    let alive = true;
    let stream = null;
    let timer = null;
    const collector = createCollector();
    const canvas = document.createElement("canvas");

    const tick = async () => {
      const video = videoRef.current;
      if (!alive || !video) return;
      if (video.readyState >= 2 && video.videoWidth) {
        const blob = await grab(video, canvas);
        if (!alive) return;
        if (blob) {
          try {
            const form = new FormData();
            form.append("file", blob, "frame.jpg");
            const r = await api("/api/persons/scan-check", { method: "POST", form });
            if (!alive) return;
            setHint(r.reason);
            setGood(r.ok);
            if (collector.offer(blob, r.ok, performance.now())) setCount(collector.frames.length);
            if (collector.done) {
              stopStream(stream);
              stream = null;
              doneRef.current([...collector.frames]);
              return;
            }
          } catch (e) {
            if (!alive) return;
            stopStream(stream);
            stream = null;
            setError(e.message);
            return;
          }
        }
      }
      timer = setTimeout(tick, CHECK_EVERY_MS);
    };

    (async () => {
      if (!navigator.mediaDevices?.getUserMedia) {
        setError(cameraErrorMessage({ name: "NoMediaDevices" }));
        return;
      }
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false,
        });
      } catch (e) {
        if (alive) setError(cameraErrorMessage(e));
        return;
      }
      if (!alive) { stopStream(stream); return; }
      videoRef.current.srcObject = stream;
      await videoRef.current.play().catch(() => {});
      setHint("หันหน้าตรงเข้ากล้อง ให้ใบหน้าอยู่ในกรอบ");
      tick();
    })();

    return () => { alive = false; clearTimeout(timer); stopStream(stream); };
  }, [attempt]);

  const retry = () => { setError(""); setCount(0); setGood(false); setHint("กำลังเปิดกล้อง…"); setAttempt((n) => n + 1); };

  return (
    <section className="scan" aria-label="สแกนใบหน้าด้วยกล้อง">
      <div className={`scan-view ${good ? "scan-good" : ""}`}>
        <video ref={videoRef} className="scan-video" playsInline muted autoPlay />
        <svg className="scan-guide" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          <defs>
            <mask id="scan-hole">
              <rect width="400" height="300" fill="#fff" />
              <ellipse cx="200" cy="146" rx="78" ry="104" fill="#000" />
            </mask>
          </defs>
          <rect width="400" height="300" className="scan-dim" mask="url(#scan-hole)" />
          <ellipse cx="200" cy="146" rx="78" ry="104" className="scan-oval" />
          {/* the detector's corners appear once the frame passes every check */}
          <path d="M100 66V26h40M260 26h40v40M300 226v40h-40M140 266h-40v-40" className="scan-corners" />
        </svg>
        {error && <div className="scan-error" role="alert">{error}</div>}
      </div>
      {!error && <p className="scan-hint" aria-live="polite">{hint}</p>}
      <div className="scan-progress" aria-label={`เก็บภาพ ${count}/${SCAN_NEED}`}>
        <ol>{Array.from({ length: SCAN_NEED }, (_, k) => <li key={k} className={k < count ? "on" : ""} />)}</ol>
        <span>เก็บภาพ {count}/{SCAN_NEED}</span>
      </div>
      <div className="scan-actions">
        {error && <button type="button" className="btn btn-small" onClick={retry}>ลองอีกครั้ง</button>}
        <button type="button" className="btn btn-small" onClick={onCancel}>ยกเลิกการสแกน</button>
      </div>
    </section>
  );
}
