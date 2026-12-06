@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0backend"
echo ระบบ AI จริง: YOLO (เทรนเอง) + ByteTrack + ArcFace ใช้เว็บแคมเป็น CAM 1 (เปิด start.bat ไว้ก่อน)
echo เพิ่มตัวเองในเมนู "รายชื่อเฝ้าระวัง" พร้อมรูปหน้าตรง แล้วเดินผ่านกล้องเพื่อทดสอบการแจ้งเตือน
C:\Users\user\smartpole-train\.venv\Scripts\python ai_pipeline.py --source 0 --camera 1 --direction in
pause
