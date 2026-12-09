"""Face quality checks used by the watchlist scan (YuNet rows are faked, so no real faces are needed)."""
import math
from pathlib import Path

import cv2
import numpy as np
import pytest

from app import faces
from app.faces import SHARP_MIN, FaceModelMissing, check_jpeg, judge

H, W = 480, 640
rng = np.random.default_rng(7)


def row(x, y, w, h, eyes=None, nose=None, score=0.95):
    """One YuNet detection: box, right eye, left eye, nose, 2 mouth corners, score."""
    re, le = eyes or ((x + 0.3 * w, y + 0.4 * h), (x + 0.7 * w, y + 0.4 * h))
    nose = nose or (x + 0.5 * w, y + 0.6 * h)
    mouth = ((x + 0.35 * w, y + 0.8 * h), (x + 0.65 * w, y + 0.8 * h))
    return [x, y, w, h, *re, *le, *nose, *mouth[0], *mouth[1], score]


def rows(*r):
    return np.array(r, dtype=np.float32)


def noise(lo=0, hi=255):
    return rng.integers(lo, hi, (H, W)).astype(np.uint8)


GOOD = row(220, 140, 200, 200)


def test_no_face():
    assert judge(np.empty((0, 15), np.float32), noise()).reason == "ไม่พบใบหน้า ให้หันหน้าเข้ากล้อง"


def test_two_faces():
    v = judge(rows(GOOD, row(10, 10, 150, 150)), noise())
    assert (v.ok, v.reason) == (False, "พบมากกว่าหนึ่งใบหน้า ให้มีคนเดียวในกล้อง")


def test_face_touching_edge():
    assert judge(rows(row(-5, 140, 200, 200)), noise()).reason == "ขยับให้ใบหน้าอยู่กลางกรอบ"


def test_small_face():
    assert judge(rows(row(270, 190, 100, 100)), noise()).reason == "ขยับเข้าใกล้กล้องอีกนิด"


def test_turned_head():
    x, y, w, h = 220, 140, 200, 200
    eye_dist = 0.4 * w
    turned = row(x, y, w, h, nose=(x + 0.5 * w + 0.25 * eye_dist, y + 0.6 * h))
    assert judge(rows(turned), noise()).reason == "หันหน้าตรงเข้ากล้อง"


def test_tilted_head():
    x, y, w, h = 220, 140, 200, 200
    re = (x + 0.3 * w, y + 0.4 * h)
    d, a = 0.4 * w, math.radians(20)
    le = (re[0] + d * math.cos(a), re[1] + d * math.sin(a))
    nose = ((re[0] + le[0]) / 2, y + 0.65 * h)
    assert judge(rows(row(x, y, w, h, eyes=(re, le), nose=nose)), noise()).reason == "หันหน้าตรงเข้ากล้อง"


def test_dark():
    assert judge(rows(GOOD), noise(20, 60)).reason == "แสงน้อยเกินไป"


def test_bright():
    assert judge(rows(GOOD), noise(210, 250)).reason == "แสงจ้าเกินไป"


def test_blurry():
    assert judge(rows(GOOD), np.full((H, W), 128, np.uint8)).reason == "ภาพเบลอ อยู่นิ่งๆ สักครู่"


def test_good_frame():
    v = judge(rows(GOOD), noise())
    assert (v.ok, v.reason) == (True, "ภาพนี้ใช้ได้")
    assert v.sharpness > SHARP_MIN


def test_check_jpeg_not_an_image():
    v = check_jpeg(b"hello")
    assert (v.ok, v.reason) == (False, "ไฟล์นี้ไม่ใช่ภาพ")


needs_model = pytest.mark.skipif(not faces.MODEL_PATH.exists(), reason="YuNet model not downloaded")


@needs_model
def test_check_jpeg_blank_photo():
    ok, jpg = cv2.imencode(".jpg", np.full((H, W, 3), 128, np.uint8))
    assert check_jpeg(jpg.tobytes()).reason == "ไม่พบใบหน้า ให้หันหน้าเข้ากล้อง"


def test_missing_model_raises(monkeypatch, tmp_path):
    monkeypatch.setattr(faces, "MODEL_PATH", tmp_path / "missing.onnx")
    faces.load_detector.cache_clear()
    try:
        with pytest.raises(FaceModelMissing):
            faces.detect(np.zeros((H, W, 3), np.uint8))
    finally:
        faces.load_detector.cache_clear()


def test_simulator_no_longer_needs_haar():
    # OpenCV 5 ships without the Haar cascade files, which broke run_webcam_demo.bat
    src = (Path(__file__).resolve().parent.parent / "simulator.py").read_text(encoding="utf-8")
    assert "haarcascade" not in src
    assert "face_boxes" in src


@needs_model
def test_face_boxes_blank_frame():
    assert faces.face_boxes(np.full((H, W, 3), 128, np.uint8)) == []


@needs_model
def test_detect_is_safe_from_two_threads():
    # laptop (landscape) and phone (portrait) scanning at once share one YuNet instance
    import threading
    errors = []

    def run(shape):
        img = np.full(shape, 128, np.uint8)
        for _ in range(60):
            try:
                faces.detect(img)
            except Exception as e:  # cv2.error "Size does not match" without a lock
                errors.append(e)

    threads = [threading.Thread(target=run, args=(s,)) for s in ((360, 640, 3), (640, 480, 3))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []


def test_tiny_second_box_is_not_a_second_person():
    # YuNet adds small false boxes on big photos; a box under a third of the main face is ignored
    v = judge(rows(row(220, 140, 200, 200), row(10, 10, 40, 40)), noise(60, 200))
    assert v.reason != "พบมากกว่าหนึ่งใบหน้า ให้มีคนเดียวในกล้อง"


def test_check_jpeg_shrinks_big_photos_before_detecting(monkeypatch):
    # YuNet misses faces wider than ~300-400 px: a 4000 px phone photo must be judged at scan size
    seen = []
    monkeypatch.setattr(faces, "detect", lambda img: seen.append(img.shape) or np.empty((0, 15), np.float32))
    ok, jpg = cv2.imencode(".jpg", np.full((3000, 4000, 3), 128, np.uint8))
    assert check_jpeg(jpg.tobytes()).reason == "ไม่พบใบหน้า ให้หันหน้าเข้ากล้อง"
    assert max(seen[0][:2]) <= 640
