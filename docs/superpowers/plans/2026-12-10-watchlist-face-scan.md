# Watchlist Face Scan Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Admin and executive accounts add watchlist persons from the existing รายชื่อเฝ้าระวัง page and capture the face live with the browser camera (5 checked frames, consent required); the AI pipeline averages the frames into one vector.

**Architecture:** The browser streams 640 px JPEGs to `POST /api/persons/scan-check`, where OpenCV YuNet (`app/faces.py`) judges each frame; 5 passing frames go to `POST /api/persons/{id}/scan`, which re-checks them, replaces the person's old images and vectors, and records consent. `run_ai_webcam.bat` (`ai_pipeline.py`) embeds every image of the current set with YOLO + ArcFace and posts their average. Through the public link, executives can do all of this, and watchlist photos load with `?token=`.

**Tech Stack:** FastAPI, SQLAlchemy/SQLite, OpenCV 5.0 `FaceDetectorYN` (YuNet 2023mar), React 18 + Vite, vitest (node env), pytest.

**Spec:** `docs/superpowers/specs/2026-12-10-watchlist-face-scan-design.md`

## Global Constraints

- Branch `ui-redesign`, local commits only, never push. Keep `:8000` runnable (restart with preview_start "smartpole"; rebuild `frontend/dist` after frontend changes).
- Edit rights: `admin, executive` only, enforced in the backend. `security` unchanged.
- Consent copy, exactly: `ได้รับความยินยอมจากเจ้าของใบหน้าแล้ว`. Backend answers 400 without `consent=true` whenever a new face is attached.
- YuNet model: `backend/models/face_detection_yunet_2023mar.onnx` (232,589 bytes, sha256 `8f2383e4…52fa4`), git-ignored. OpenCV cannot open it from the Thai project path: load it from bytes, `cv2.FaceDetectorYN.create("onnx", np.frombuffer(data, np.uint8), np.empty(0, np.uint8), (w, h), 0.8)`.
- Quality thresholds: face width ≥ 112 px; nose offset from eye midpoint ≤ 0.15 × eye distance; eye-line tilt ≤ 15°; mean face brightness 60–200; Laplacian variance ≥ `SHARP_MIN` (start 40, tune on the real webcam, ledger the final value).
- Through the public link: `photo_url` is no longer stripped; `/media/faces/*` needs a valid non-admin `?token=`; `snapshot_url`, `frame_url`, `rtsp_url`, `/media/snapshots/*` stay laptop-only. `DEMO_MODE` still blocks face uploads.
- Tests never write into the real `backend/media/`: use the `media_dir` fixture from Task 2.
- UI: design B tokens, border-radius 0–2 px, no gradients (`styles.test.js` enforces), Thai copy from the spec, works at 375 px wide.

## Review Focus

1. iPhone Safari over the link shows a black preview unless the `<video>` has `playsInline` and `muted` → pinned by a source test in Task 6.
2. Closing the dialog, pressing ยกเลิก or leaving the page while scanning must turn the camera off → `stopStream` test in Task 5 and a source test in Task 6.
3. A face cut off by the frame edge passes size and frontal checks but embeds badly → `judge` returns `ขยับให้ใบหน้าอยู่กลางกรอบ` (Task 1).
4. A non-image or huge upload to `scan-check` → 400 before decoding, no 500 (Task 2).
5. Frames that pass in the browser but fail the server re-check (light changed, tampered client) → 400 `ภาพที่ผ่านเกณฑ์มีไม่พอ สแกนใหม่อีกครั้ง` and the person's old photo and vectors stay (Task 2).

---

### Task 1: Face quality checker

**Files:**
- Create: `backend/app/faces.py`, `backend/models/README.md`
- Test: `backend/tests/test_faces.py`

**Interfaces:**
- Produces: `class FaceModelMissing(Exception)`; `@dataclass Verdict(ok: bool, reason: str, sharpness: float = 0.0)`; `judge(rows: np.ndarray, gray: np.ndarray) -> Verdict` (rows are YuNet N×15: x, y, w, h, right eye x/y, left eye x/y, nose x/y, mouth corners, score); `detect(img_bgr) -> np.ndarray` (raises `FaceModelMissing`); `check_jpeg(data: bytes) -> Verdict` (undecodable → `Verdict(False, "ไฟล์นี้ไม่ใช่ภาพ")`); `face_boxes(img_bgr) -> list[tuple[int, int, int, int]]`; constants `MIN_FACE_PX = 112`, `SHARP_MIN`.

- [ ] **Step 1: Write the failing tests** with a helper `row(x, y, w, h, eyes=((x+0.3w, y+0.4h), (x+0.7w, y+0.4h)), nose=(x+0.5w, y+0.6h))` and `gray` images (noise = sharp, flat 128 = blurry). Reasons are checked in this order and must equal exactly:
  - `test_no_face` → `ไม่พบใบหน้า ให้หันหน้าเข้ากล้อง`
  - `test_two_faces` → `พบมากกว่าหนึ่งใบหน้า ให้มีคนเดียวในกล้อง`
  - `test_face_touching_edge` (x = -5) → `ขยับให้ใบหน้าอยู่กลางกรอบ`
  - `test_small_face` (w = 100) → `ขยับเข้าใกล้กล้องอีกนิด`
  - `test_turned_head` (nose 0.25 × eye distance off centre) and `test_tilted_head` (20°) → `หันหน้าตรงเข้ากล้อง`
  - `test_dark` (face mean 40) → `แสงน้อยเกินไป`; `test_bright` (mean 230) → `แสงจ้าเกินไป`
  - `test_blurry` (flat face) → `ภาพเบลอ อยู่นิ่งๆ สักครู่`
  - `test_good_frame` → `ok is True`, reason `ภาพนี้ใช้ได้`, `sharpness > SHARP_MIN`
  - `test_check_jpeg_not_an_image` (`b"hello"`) → not ok, `ไฟล์นี้ไม่ใช่ภาพ`
  - `test_check_jpeg_blank_photo` (encoded grey 640×480; skip if the model file is missing) → `ไม่พบใบหน้า ให้หันหน้าเข้ากล้อง`
  - `test_missing_model_raises` (monkeypatch the model path to a missing file, clear the cache) → `FaceModelMissing`
- [ ] **Step 2: Run** `cd backend && .venv/Scripts/python.exe -m pytest tests/test_faces.py -q`. Expected: fail with `ModuleNotFoundError: app.faces`.
- [ ] **Step 3: Implement `app/faces.py`.** `judge` is pure. Brightness and sharpness use the face box clipped to the image; sharpness = `cv2.Laplacian(face, cv2.CV_64F).var()`. The detector is cached (one instance, `setInputSize` per frame). Load from bytes as in Global Constraints. `models/README.md` says where to download YuNet from and that it is git-ignored.
- [ ] **Step 4: Run** the same command. Expected: all pass.
- [ ] **Step 5: Commit** `feat(faces): YuNet face quality checks`.

### Task 2: Backend enrolment, permissions and consent

**Files:**
- Modify: `backend/app/models.py`, `backend/app/main.py`, `backend/tests/conftest.py`, `backend/tests/test_public_link.py`
- Test: `backend/tests/test_enrol.py`

**Interfaces:**
- Consumes: `faces.check_jpeg`, `faces.FaceModelMissing` (Task 1).
- Produces: model `FaceImage(image_id, person_id → persons, path, created_at)` with `Person.images` (cascade delete); model `FaceConsent(consent_id, person_id: int (no FK, kept after delete), person_name, user_id → users, method "scan" | "upload", created_at)`; routes `POST /api/persons/scan-check` (form `file`) → `{"ok", "reason"}`; `POST /api/persons/{id}/scan` (form `files` × 3–5, `consent`) → `person_out`; `POST /api/persons/{id}/photo` gains form `consent`; fixture `media_dir` (tmp dir patched into `config.MEDIA_DIR` and into the `/media` StaticFiles mount's `all_directories`, with `faces/` and `snapshots/`).

- [ ] **Step 1: Write the failing tests** (monkeypatch `app.main.faces.check_jpeg` to a fake that passes or fails per frame, so no real faces are needed):
  - `test_security_cannot_change_watchlist`: security gets 403 on create, update, delete, `/photo`, `/scan`, `scan-check`.
  - `test_executive_manages_watchlist_on_laptop` and `test_executive_manages_watchlist_through_link` (TUNNEL header): create 200, scan 200, delete 200.
  - `test_scan_needs_consent`: no `consent` → 400 `ต้องยืนยันว่าได้รับความยินยอมจากเจ้าของใบหน้าแล้ว`, no file written, no `FaceImage` rows.
  - `test_scan_replaces_old_face`: person with an embedding and an old image file → after scan, 0 embeddings, old file gone, 5 new `faces/{id}_{batch}_{k}.jpg`, `photo_path` = the frame the fake rates sharpest, 1 `FaceConsent(method="scan")`.
  - `test_scan_refuses_when_server_check_fails`: 3 of 5 frames fail → 400 `ภาพที่ผ่านเกณฑ์มีไม่พอ สแกนใหม่อีกครั้ง`; old photo and embedding unchanged.
  - `test_scan_needs_three_to_five_frames`: 2 or 6 frames → 400.
  - `test_scan_check_rejects_non_images_and_big_files`: `text/plain` → 400; 3 MB → 400 `ภาพต้องมีขนาดไม่เกิน 2 MB`.
  - `test_scan_check_without_model`: fake raises `FaceModelMissing` → 503 `ยังไม่มีไฟล์โมเดลตรวจจับใบหน้า ใช้ปุ่มอัปโหลดไฟล์แทนได้`.
  - `test_upload_needs_consent_and_one_face`: no consent → 400; fake reason "พบมากกว่าหนึ่งใบหน้า…" → 400 with that reason; one face → 200, old embeddings cleared, `FaceConsent(method="upload")`; model missing → upload still accepted.
  - `test_delete_person_removes_face_files`: files gone, `FaceConsent` row kept.
  - `test_demo_mode_still_blocks_face_upload`: `DEMO_MODE` → `/scan` and `/photo` 403.
  - Replace `test_tunnel_blocks_person_photo_upload_for_any_role` in `test_public_link.py` with `test_tunnel_admin_still_cannot_upload` (admin token through TUNNEL → 403).
- [ ] **Step 2: Run** `pytest tests/test_enrol.py tests/test_public_link.py -q`. Expected: fail (routes and models missing, security gets 200 today).
- [ ] **Step 3: Implement.** `create/update/delete/photo` use `EXEC_OR_ADMIN`. New dependency `not_demo_mode` (DEMO_MODE only) on `/photo` and `/scan`; user management keeps `NOT_IN_DEMO`. One helper `replace_face(db, person, images: list[tuple[bytes, str]], best: int, method: str, user)` does the delete-old / write-new / `photo_path` / consent / `index.dirty = True` work for both routes. `scan-check` accepts `image/jpeg`, `image/png`, `image/webp` up to 2 MB and never stores the frame. `/scan` re-checks every frame with `check_jpeg`; fewer than 3 passes → refuse; it keeps only the passing frames. `delete_person` unlinks `photo_path` and image files.
- [ ] **Step 4: Run** the full backend suite `PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -m pytest tests -q -p no:warnings`. Expected: all pass.
- [ ] **Step 5: Commit** `feat(persons): scan enrolment, consent, executive rights`.

### Task 3: Watchlist photos through the link

**Files:**
- Modify: `backend/app/exposure.py`, `backend/app/main.py`, `backend/tests/test_public_link.py`, `frontend/src/api.js`, `frontend/src/components/ui.jsx`
- Test: `backend/tests/test_public_link.py`, `frontend/src/api.test.js`

**Interfaces:**
- Produces: `PublicLinkMiddleware(app, media_token_ok: Callable[[str], bool] | None = None)`; `exposure.IMAGE_KEYS == {"snapshot_url", "frame_url", "rtsp_url"}`; `withToken(url: string | null, token?: string) -> string | null` in `api.js`.

- [ ] **Step 1: Write the failing tests.** Backend: `test_tunnel_gets_alerts_without_camera_images` (the old image test, now `photo_url == "/media/faces/1_registered.jpg"`, `snapshot_url`/`frame_url` None); `test_tunnel_face_photo_needs_token` parametrized: no token 403, `token=garbage` 403, admin token 403, security token 200 (file in `media_dir`); `test_tunnel_camera_images_stay_blocked_with_token` (`/media/snapshots/a_face.jpg?token=<security>` → 403); update `test_hub_strips_images_only_for_public_sockets` (photo_url kept, snapshot_url None). Frontend `api.test.js`: `withToken("/media/faces/a.jpg", "t k")` → `"/media/faces/a.jpg?token=t%20k"`; `withToken(null, "t")` → null; `withToken("blob:x", "t")` unchanged; no token → unchanged.
- [ ] **Step 2: Run** backend and `npx vitest run src/api.test.js`. Expected: fail.
- [ ] **Step 3: Implement.** In `main.py`, `media_token_ok(token)` opens a `SessionLocal`, uses `user_from_token`, and allows any role but admin; pass it to `add_middleware`. The middleware lets `/media/faces/` through for a public request when the `token` query value passes; everything else in `BLOCKED_PREFIXES` stays blocked. `Avatar` renders `src={withToken(url)}`.
- [ ] **Step 4: Run** both suites. Expected: all pass.
- [ ] **Step 5: Commit** `feat(link): watchlist photos through the link with a login token`.

### Task 4: Pipeline averages the scanned frames

**Files:**
- Modify: `backend/app/main.py` (`ingest_watchlist`), `backend/pipeline_client.py`, `backend/ai_pipeline.py`
- Test: `backend/tests/test_pipeline_client.py`, `backend/tests/test_enrol.py`

**Interfaces:**
- Consumes: `Person.images` (Task 2).
- Produces: `/api/ingest/watchlist` items gain `photo_urls: list[str]` (image set in order, or `[photo_url]` when a person has no `FaceImage` rows, or `[]`); `average_embedding(vectors: list[Sequence[float]]) -> list[float]` in `pipeline_client.py`.

- [ ] **Step 1: Write the failing tests:** `test_watchlist_lists_every_scanned_image` (5 urls in order); `test_watchlist_falls_back_to_photo_url`; `test_average_embedding_is_unit_length_mean` (`[[1,0],[0,1]]` → `[0.7071, 0.7071]` ±1e-4); `test_average_embedding_refuses_empty` (`ValueError`).
- [ ] **Step 2: Run** `pytest tests/test_pipeline_client.py tests/test_enrol.py -q`. Expected: fail.
- [ ] **Step 3: Implement.** `enrol_pending` embeds every url in `p.get("photo_urls") or [p["photo_url"]]` (biggest YOLO face, `square_crop`, ArcFace), skips images without a face, and posts `average_embedding` once with `image_path` = the first url. `skipped` is keyed by `(person_id, photo_url)` so a re-scan is retried. Log `[enrol] person N: face vector from K images`.
- [ ] **Step 4: Run** the full backend suite. Expected: all pass. (`ai_pipeline.py` runs only in the training venv: verified live in Task 8.)
- [ ] **Step 5: Commit** `feat(pipeline): average the scanned frames into one vector`.

### Task 5: Scan logic in the browser

**Files:**
- Create: `frontend/src/faceScan.js`
- Test: `frontend/src/faceScan.test.js`

**Interfaces:**
- Produces: `cameraErrorMessage(err) -> string`; `createCollector({ need = 5, gapMs = 250 } = {}) -> { offer(frame, ok: boolean, now: number) -> boolean, done: boolean, frames: any[], reset() }`; `stopStream(stream) -> void`; `SCAN_NEED = 5`.

- [ ] **Step 1: Write the failing tests.** Messages, exactly:
  - `NotAllowedError` or `SecurityError` → `ไม่ได้รับอนุญาตให้ใช้กล้อง กดไอคอนกล้องที่แถบที่อยู่แล้วเลือกอนุญาต`
  - `NotFoundError` or `OverconstrainedError` → `ไม่พบกล้องบนเครื่องนี้ ใช้ปุ่มอัปโหลดไฟล์แทนได้`
  - `NotReadableError` or `AbortError` → `กล้องถูกโปรแกรมอื่นใช้อยู่ (เช่น run_ai_webcam.bat) ปิดก่อนแล้วลองใหม่`
  - `{ name: "NoMediaDevices" }` and anything unknown → `เบราว์เซอร์นี้เปิดกล้องไม่ได้ ใช้ปุ่มอัปโหลดไฟล์แทนได้`

  Collector: rejects `ok=false`; rejects a frame 200 ms after the last kept one; keeps 5 at ≥ 250 ms apart, then `done` and refuses more; `reset()` empties it. `stopStream`: calls `stop()` on every track; `null` is fine.
- [ ] **Step 2: Run** `npx vitest run src/faceScan.test.js`. Expected: fail (module missing).
- [ ] **Step 3: Implement** `faceScan.js`.
- [ ] **Step 4: Run** `npm test`. Expected: all pass.
- [ ] **Step 5: Commit** `feat(scan): camera messages and frame collector`.

### Task 6: Scan dialog on the watchlist page

**Files:**
- Create: `frontend/src/components/FaceScanner.jsx`
- Modify: `frontend/src/pages/Persons.jsx`, `frontend/src/mobile/MMe.jsx`, `frontend/src/styles/pages.css`
- Test: `frontend/src/faceScanner.source.test.js`

**Interfaces:**
- Consumes: Task 5 helpers; `/api/persons/scan-check`, `/api/persons/{id}/scan`, `/photo` with `consent` (Task 2).
- Produces: `<FaceScanner onDone={(blobs: Blob[]) => void} onCancel={() => void} />`.

- [ ] **Step 1: Write the failing source test** (reads the JSX as text, like `styles.test.js`): FaceScanner has `playsInline` and `muted` on the `<video>`; its effect cleanup calls `stopStream`; `Persons.jsx` sets `canEdit` for `admin` and `executive` and contains the exact consent copy.
- [ ] **Step 2: Run** `npx vitest run src/faceScanner.source.test.js`. Expected: fail.
- [ ] **Step 3: Implement.**
  - **FaceScanner:** `getUserMedia({ video: { facingMode: "user", width: { ideal: 640 } }, audio: false })`. Without `navigator.mediaDevices`, show the `NoMediaDevices` message. Mirrored preview with an oval guide, green while frames pass. Hint line shows the server reason. Progress `เก็บภาพ k/5`.
  - **Check loop:** one check in flight at a time, the next sent about 350 ms after the answer. Capture unmirrored to a 640-wide canvas, JPEG quality 0.9. A 503 shows its message and stops the loop.
  - **When 5 frames are kept:** stop the camera and show the 5 thumbnails with a สแกนใหม่ button.
  - **PersonForm:** buttons `สแกนใบหน้าด้วยกล้อง` / `อัปโหลดไฟล์แทน`; consent checkbox shown once a new face exists; บันทึก disabled until it is ticked. Save calls `/scan` with `files` + `consent=true` (or `/photo`). If the face step fails after the person was created, keep the dialog open in edit mode for that person, with the error shown.
  - **Card:** pending text becomes `รอระบบ AI สร้างเวกเตอร์ใบหน้า (เปิด run_ai_webcam.bat)`.
  - **MMe:** admin/executive get a `เพิ่มบุคคลเฝ้าระวัง` link to `/persons` above `เปิดเว็บเต็ม`.
  - **CSS:** the dialog stacks to one column under 520 px.
- [ ] **Step 4: Run** `npm test` and `npm run build`. Expected: all pass, build ok. Restart `:8000`.
- [ ] **Step 5: Verify in the browser pane** with the laptop's real webcam as executive: denied-permission message (if the pane can be made to deny), guide turns green, 5 frames, consent gates บันทึก, card shows the pending text; resize to 375 px and check the dialog. Screenshot each state to the scratchpad.
- [ ] **Step 6: Commit** `feat(persons): live face scan dialog`.

### Task 7: Webcam demo on YuNet

**Files:**
- Modify: `backend/simulator.py`
- Test: `backend/tests/test_faces.py`

**Interfaces:**
- Consumes: `faces.face_boxes` (Task 1).

- [ ] **Step 1: Write the failing test** `test_simulator_no_longer_needs_haar`: `simulator.py` source has no `haarcascade` and imports `face_boxes`. Also `test_face_boxes_blank_frame` → `[]` (skip without model).
- [ ] **Step 2: Run** `pytest tests/test_faces.py -q`. Expected: fail.
- [ ] **Step 3: Implement.** `WebcamCamera` uses `face_boxes` instead of `CascadeClassifier` (drop the temp copy). If the model is missing, print `ไม่พบไฟล์โมเดลตรวจจับใบหน้า backend/models/face_detection_yunet_2023mar.onnx` and run the other cameras.
- [ ] **Step 4: Run** the full suite. Then run `run_webcam_demo.bat` for about 20 s with the webcam free. Expected: CAM 1 frames reach `/api/cameras/1/latest.jpg`, and a face in front of the camera makes a "[แจ้งเตือน] CAM 1" line. Stop it.
- [ ] **Step 5: Commit** `fix(demo): webcam demo uses YuNet (OpenCV 5 has no Haar files)`.

### Task 8: Live end-to-end and handover

**Files:**
- Modify: `deploy/tunnel/README-th.md`, side-session notes `redesign-status.md`

- [ ] **Step 1:** In the browser pane on the laptop as executive, scan a real face, tick consent, save. Close the scanner so the webcam is free. Run `run_ai_webcam.bat`, and within 30 s expect `[enrol] person N: face vector from 5 images`. Reload: card shows `พร้อมจดจำ (1 เวกเตอร์ใบหน้า)`. Face the webcam: expect an alert for that person. Stop the pipeline.
- [ ] **Step 2:** Through the trycloudflare link at phone size as executive: the persons page shows photos, `scan-check` answers, and the admin login is still refused.
- [ ] **Step 3:** Add a "เพิ่มบุคคลด้วยการสแกน" section to `deploy/tunnel/README-th.md` (order: scan → close dialog → `run_ai_webcam.bat` → wait 15 s). Copy the screenshots to `docs/screenshots/2026-12-civic/` as `p-01…`, send them to the user, update the notes.
- [ ] **Step 4: Commit** `docs: face scan guide and screenshots`.
