# โมเดลในโฟลเดอร์นี้ (git ไม่เก็บไฟล์โมเดล)

| ไฟล์ | ใช้ทำอะไร | ที่มา |
|---|---|---|
| `face_yolov8n.pt` | ตรวจจับใบหน้าในระบบ AI จริง (`ai_pipeline.py`) | ทีมเทรนเอง |
| `arcface_w600k_mbf.onnx` | สร้างเวกเตอร์ใบหน้า 512 มิติ | InsightFace (w600k MobileFaceNet) |
| `face_detection_yunet_2023mar.onnx` | ตรวจคุณภาพภาพตอนสแกนใบหน้าในหน้า "รายชื่อเฝ้าระวัง" และใช้ใน `run_webcam_demo.bat` | OpenCV Zoo, สัญญาอนุญาต MIT |

ดาวน์โหลด YuNet (232,589 ไบต์) มาวางไว้ในโฟลเดอร์นี้:

```
https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
```

ตรวจไฟล์ด้วย SHA-256: `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`

ถ้าไม่มีไฟล์นี้ การสแกนใบหน้าจะใช้ไม่ได้ (หน้าเว็บบอกให้อัปโหลดไฟล์แทน) แต่ส่วนอื่นของระบบยังทำงานปกติ
