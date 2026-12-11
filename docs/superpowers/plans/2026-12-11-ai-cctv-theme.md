# ธีม "จอเวรบนโต๊ะ" Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** เปลี่ยนหน้าตาเว็บ Smart Pole ทุกหน้า (เดสก์ท็อป + `/m` + PWA) จากธีม "ป้ายเมือง" เป็นธีม "จอเวรบนโต๊ะ" (AI + ความปลอดภัย + CCTV) โดยไม่เปลี่ยนพฤติกรรม

**Architecture:** เขียน `tokens.css` ใหม่ด้วยชื่อ token ตามบทบาท (จอ/โต๊ะ/ฟ้าสแกน/อำพัน/แดง) แล้วย้ายไฟล์ CSS ทีละไฟล์มาใช้ token ใหม่ เทสต์ต่อไฟล์คอยจับว่ายังมี token เก่าหรือสีฮาร์ดโค้ดหลงอยู่ไหม คอนทราสต์ตรวจด้วย vitest ที่อ่านค่าจาก `tokens.css` โดยตรง ใน JSX แก้เฉพาะภาพประกอบ (SVG) และ className

**Tech Stack:** React 18 + Vite 5, CSS เขียนเอง, vitest 2, @fontsource, Python 3 + Pillow (ไอคอน PNG)

**Spec:** `docs/superpowers/specs/2026-12-11-ai-cctv-theme-design.md`

## Global Constraints

- ห้าม `linear-gradient(` `radial-gradient(` `conic-gradient(` ใน CSS (ใช้ `repeating-linear-gradient` ได้), ห้าม `text-shadow`, `backdrop-filter`, glow/neon
- ฟอนต์โหลดจาก @fontsource ในเครื่องเท่านั้น (ห้าม Google Fonts CDN: วันสอบอาจไม่มีเน็ต)
- ห้ามแก้ API calls, เงื่อนไขบทบาท, ข้อความภาษาไทย, การซ่อนภาพผ่านลิงก์สาธารณะ
- คอนทราสต์: ข้อความ ≥ 4.5:1, กราฟิก/ขอบช่องกรอก/วงโฟกัส ≥ 3:1
- ทำบน `ui-redesign` ในโฟลเดอร์ร่วม: ไม่สลับ branch, ไม่ stash, **ไม่ push**; commit ธีมทีเดียวตอนท้าย (ระหว่างทางเป็นธีมผสม ถ้ามีใคร push จะขึ้น Render ทันที)
- ทำงานบน Vite dev 5173 (proxy ไป 8000 ที่รันอยู่แล้ว) จนถึง Task 8 จึง build ทับ `frontend/dist`

## Review Focus

1. ตัวเลขตัวนับ 5–6 หลัก ("10,000") และชื่อไทยยาวที่ 375px ต้องไม่ล้นกรอบ → ตรวจในเบราว์เซอร์ Task 4/7/8
2. โหมดลิงก์สาธารณะ (ภาพกล้อง = null) ต้องดูตั้งใจ ไม่ใช่พัง: `.feed-empty`, `.detail-noframe`, `.face-thumb-none` → ตรวจ Task 5
3. ผู้ใช้ตั้ง "ลดการเคลื่อนไหว": REC กะพริบ, จุดสแกนวิ่ง, หน้าจอ Blacklist ต้องหยุดนิ่ง → เทสต์ Task 1 คุมกฎ global
4. วงโฟกัสคีย์บอร์ดบนพื้นจอ (เมนูข้าง, แท็บมือถือ) ต้องมองเห็น → ใช้ `--scan` บนพื้นจอ ตรวจ Task 2/7
5. แล็ปท็อปวันสอบไม่มีเน็ต → ฟอนต์ต้องมาจาก bundle → เทสต์ Task 1

---

### Task 1: Tokens, ฟอนต์ และเทสต์คุมธีม

**Files:**
- Modify: `frontend/src/styles/tokens.css` (เขียนใหม่ทั้งไฟล์)
- Modify: `frontend/src/main.jsx` (import ฟอนต์), `frontend/package.json` + lock
- Modify: `frontend/src/styles.test.js`
- Create: `frontend/src/theme.test.js`

**Interfaces — Produces (ทุก Task ถัดไปใช้):**
- สี: `--mon #0A1622`, `--mon-2 #13283A`, `--mon-line #24394D`, `--on-mon #E3EAF0`, `--on-mon-2 #9DB0C1`, `--desk #EEF2F5`, `--sheet #FFFFFF`, `--field #FFFFFF`, `--ink #0A1622`, `--ink-2 #4A5D6E`, `--ink-3` (placeholder), `--rule #C5D0DA`, `--rule-strong #7D8E9E`, `--wash` (hover บนโต๊ะ), `--scan #38BDF8`, `--scan-ink #0369A1`, `--scan-tint`, `--amber #F5B700`, `--amber-ink #8A5A00`, `--amber-tint`, `--stop #C4262C`, `--stop-tint`, `--stop-text`, `--stop-on-mon #FF6B6F`, `--go #1A7F4B`, `--go-on-mon` (จุดสถานะบนจอ)
- ฟอนต์: `--font` (IBM Plex Sans Thai), `--head` (Chakra Petch), `--mono` (IBM Plex Mono)
- อื่น ๆ: `--r: 4px`, `--hazard` (แถบอำพัน/จอ), `--bbox-tl/-tr/-bl/-br` (url SVG มุม L สำหรับ mask)

- [ ] **Step 1: เขียนเทสต์** `theme.test.js`
  - `contrast(fg, bg)` ตามสูตร WCAG; อ่าน `--name: #hex` จาก tokens.css
  - `it.each(TEXT_PAIRS)` ≥ 4.5: ink/desk, ink/sheet, ink-2/desk, ink-2/sheet, ink-2/wash, ink-3/field, on-mon/mon, on-mon/mon-2, on-mon-2/mon, on-mon-2/mon-2, scan/mon, scan/mon-2, amber/mon, stop-on-mon/mon, mon/scan, `#FFFFFF`/scan-ink, scan-ink/desk, scan-ink/sheet, scan-ink/scan-tint, mon/amber, amber-ink/sheet, amber-ink/desk, amber-ink/amber-tint, `#FFFFFF`/stop, stop-text/stop-tint, stop-text/sheet, go/sheet, go/desk
  - `it.each(GRAPHIC_PAIRS)` ≥ 3: rule-strong/field, scan-ink/desk, scan/mon, scan-ink/sheet (ขอบแท่งกราฟ), amber-ink/sheet
  - `it("ไม่โหลดฟอนต์จากเน็ต")`: `index.html` และทุก CSS ไม่มี `fonts.googleapis`; `main.jsx` import `@fontsource/chakra-petch` และ `@fontsource/ibm-plex-sans-thai` และไม่มี `anuphan`/`doto`
  - `it("ปิดแอนิเมชันเมื่อผู้ใช้ขอ")`: tokens.css มี `@media (prefers-reduced-motion: reduce)` ที่ตั้ง `animation: none !important`
- [ ] **Step 2: ขยาย `styles.test.js`** (ทุกไฟล์ CSS เดิม 8 ไฟล์):
  - `"%s uses no retired token"`: ไม่มี `var(--concrete|paper|signal|signal-tint|info|info-tint|vip-text|on-ink|on-ink-2|led|led-in|led-out|led-inside)` (ใช้ regex ขอบคำ `var\(--(name)\)`)
  - `"%s keeps colours in tokens"`: ไฟล์ที่ไม่ใช่ tokens.css ไม่มีเลขฐานสิบหกสีอื่นนอกจาก `#fff`/`#000` (ไม่สนตัวพิมพ์)
  - `"%s has no glow"`: ไม่มี `text-shadow`, `backdrop-filter`, `drop-shadow`
- [ ] **Step 3: รัน** `npm test` → คาดว่า theme.test.js FAIL (token ยังไม่มี), styles.test.js FAIL ทุกไฟล์ยกเว้นที่ยังไม่ใช้ token เก่า
- [ ] **Step 4: ติดตั้งฟอนต์** `npm i @fontsource/chakra-petch @fontsource/ibm-plex-sans-thai && npm rm @fontsource/anuphan @fontsource/doto`; `main.jsx` import chakra-petch 500/600/700, ibm-plex-sans-thai 400/500/600, ibm-plex-mono 400/600 (เดิม)
- [ ] **Step 5: เขียน tokens.css ใหม่** ตามค่าใน Interfaces (ปรับเฉดได้นิดหน่อยถ้าคู่ไหนไม่ผ่าน), `color-scheme: light`, คงบล็อก reduced-motion เดิม (`.gate-scan` ซ่อน)
- [ ] **Step 6: รัน** `npx vitest run src/theme.test.js` → PASS

### Task 2: กรอบแอป + องค์ประกอบพื้นฐาน + กรอบตรวจจับ

**Files:** Modify `frontend/src/styles/base.css`, `frontend/src/styles/shell.css`, `frontend/src/components/Layout.jsx` (โลโก้ SVG เท่านั้น)

**Interfaces — Produces:** คลาส `.bbox` (ต้องมี `position: relative` หรือ absolute บนตัวเอง; สีมุมจาก `--bbox-color`, ค่าเริ่มต้น `--scan`; ขนาดมุม `--bbox-size` 12px) ใช้ซ้อนบน `.avatar`, `.face-thumb`, `.compare figure`, ภาพหน้าเข้าสู่ระบบ, หน้าจอ Blacklist; ตัวแปร `--bbox-color` ตั้งตามประเภทใน `.avatar-blacklist`/`.face-thumb-blacklist` (แดง), `-vip` (อำพัน)

- [ ] **Step 1:** `base.css`: body = desk/ink/`--font`; h1–h3 = `--head`; `.btn` ขอบ 1.5px rule-strong บน sheet, hover ink; `.btn-primary` = scan + ตัวอักษร mon, hover mon + ตัวอักษร scan; `.btn-danger` = stop; `.btn-ghost-dark` ใช้ mon-line/on-mon; `.panel`/`.table-wrap`/`.modal` = sheet + ขอบ 1px rule + `--r`; `.modal-head` = mon; `.page-head` เส้นล่าง 1px rule + h1 มีขีดฟ้าเล็กด้านหน้า (`::before`); แท็บที่เลือก = mon/on-mon; `.dir-in` = scan-tint/scan-ink "↑", `.dir-out` = amber-tint/amber-ink "↓"; `.tag-vip` = amber/mon "★"; `.role-admin` mon/scan, `.role-executive` scan-ink/#fff; `:focus-visible` = scan-ink; scrollbar = rule-strong
- [ ] **Step 2:** `.bbox::after` ด้วย `mask`/`-webkit-mask` 4 ชั้นจาก `--bbox-tl/tr/bl/br` วางมุม `no-repeat` ขนาด `var(--bbox-size)`, `background: var(--bbox-color)`, `inset: 0`, `pointer-events: none`; ใส่ `.bbox` ให้ `.avatar` และ `.face-thumb` ผ่าน CSS ไม่ต้องแก้ JSX (ใช้ selector `.avatar, .face-thumb` ไปที่กฎเดียวกับ `.bbox`)
- [ ] **Step 3:** `shell.css`: `.side`/`.topbar` = mon, เส้น mon-line, ลิงก์ on-mon-2, hover mon-2; `.nav-link.active` = mon-2 + ขีดซ้าย 3px scan + ตัวอักษร #fff (ไอคอนคงไว้ ไม่ใช้ลูกศรแทนแล้ว); focus บนจอ = `outline: 3px solid var(--scan)`; `.live-online .live-dot` = go-on-mon; `.side-link` = scan; แบนเนอร์: blacklist = stop + แถบ hazard ล่าง, vip = amber/mon
- [ ] **Step 4:** `Layout.jsx`: แทน SVG เสาในโลโก้ด้วยเลนส์กล้อง (วงนอก + วงใน) ในมุมกรอบตรวจจับ 4 มุม, `aria-hidden`; `.brand-plate` = ไม่มีพื้นเหลืองแล้ว: ไอคอนฟ้า + "Smart Pole" สี #fff ฟอนต์ `--head`; topbar `strong` เป็นแบบเดียวกัน
- [ ] **Step 5:** `npx vitest run src/styles.test.js` → base.css, shell.css PASS; เปิด `http://localhost:5173/` (preview `smartpole-dev`) ล็อกอิน admin ตรวจเมนูข้าง, Tab คีย์บอร์ดเห็นวงโฟกัส, console ไม่มี error

### Task 3: หน้าเข้าสู่ระบบ

**Files:** Modify `frontend/src/styles/login.css`, `frontend/src/pages/Login.jsx` (เฉพาะ `<section className="login-art">`)

- [ ] **Step 1:** `Login.jsx`: SVG ใหม่ viewBox 400×300 "ภาพจากกล้อง": เงาคน 2 คน (วงกลม + สี่เหลี่ยม ไม่มีหน้าจริง), มุมกรอบตรวจจับฟ้ารอบหัวคนหนึ่ง + ป้าย mono `FACE 0.97`, เส้นนับคนประฟ้าแนวนอน (คลาส `lp-line` เดิม ยังวิ่ง), ลูกศร ↑ เข้า; OSD มุมบน `● REC` (แดง) `CAM 01` และเวลา `14:03:22` เป็น `<text>`; ข้อความ caption เดิมทั้งสองบรรทัด
- [ ] **Step 2:** `login.css`: `.login-art` = mon; ฟอร์มบนโต๊ะ; h1 = `--head` เส้นล่าง 1px rule; `.login-demo` = sheet ขอบประ rule-strong; ≤860px คงเลย์เอาต์แนวตั้งเดิม
- [ ] **Step 3:** styles.test (login.css) PASS; เปิด `/login` ที่ 1440 และ 375 ตรวจว่าภาพไม่ดันฟอร์มเลยจอ

### Task 4: แดชบอร์ด

**Files:** Modify `frontend/src/styles/dashboard.css` (Charts.jsx/Tally.jsx ไม่ต้องแก้)

- [ ] **Step 1:** กระดาน: `.led` (ใน base.css ย้ายมาใช้ mon/on-mon), `.led-num` = `--head` 700 tabular; สี: in = scan, out = amber, inside = #fff; เส้นคั่น mon-line; `.gate-rule` ประ scan + ป้าย scan บน mon; `.gate-scan` = scan
- [ ] **Step 2:** วัดความกว้าง "10,000" ด้วย Chakra Petch ในเบราว์เซอร์ (`getBoundingClientRect` ของ span ที่ font-size 100px) แล้วตั้ง `.tally-num { font-size: min(76px, Ncqi) }` ให้ 6 อักขระพอดีคอลัมน์; แก้คอมเมนต์อธิบายตัวเลขใหม่
- [ ] **Step 3:** ป้ายข้างกระดาน: `.ga-blacklist` stop, `.ga-vip` amber/mon, `.ga-pending` sheet + hazard บน; กราฟ: `.bar-in` fill scan stroke scan-ink, `.bar-out` fill amber stroke amber-ink, `.gate-line` ink, `.sw-in/.sw-out` ตรงกัน; เลนกล้อง: `.lane-in` scan-tint/scan-ink, `.lane-out` amber-tint/amber-ink; `.cam` sheet ขอบ rule, ออฟไลน์ขอบ stop; `.pole-mark` = mon
- [ ] **Step 4:** styles.test (dashboard.css) PASS; ตรวจ `/` ที่ 1440, 1100, 375 (ตัวเลขไม่ล้น, กราฟสีตรงตัวนับ)

### Task 5: หน้าข้อมูล (ภาพสด, การแจ้งเตือน, ประวัติ, รายชื่อ+สแกน, รายงาน, กล้อง, ผู้ใช้, รายละเอียด)

**Files:** Modify `frontend/src/styles/pages.css`, `frontend/src/components/FaceScanner.jsx` (เฉพาะ SVG ไกด์)

- [ ] **Step 1:** ภาพกล้อง: `.feed-box`/`.live-cell` = mon; `.feed-meta` = แถบ OSD: `--mono` 12px บนพื้น `rgba(10,22,34,.78)` ตัวอักษร on-mon; `.feed-live.on` = จุดแดง stop-on-mon กะพริบ ตัวอักษร #fff บน stop; `.feed-dir-in` scan, `-out` amber; `.feed-empty` = mon โปร่ง + hazard ล่าง ตัวอักษร amber; `.live-cell-cap` เส้นบน scan
- [ ] **Step 2:** ตั๋วแจ้งเตือน/การ์ดบุคคล: sheet ขอบ 1px rule + ขอบซ้าย 5px ตามประเภท (stop / amber / rule-strong), Blacklist ยังไม่รับทราบ = stop-tint; เวลา mono; `.summary` = sheet, `.summary-num` = `--head`, in = scan-ink, out = amber-ink; `.consent` = amber-tint ขอบ amber-ink; `.compare-sim` = mon + ตัวเลข mono สีตามประเภท
- [ ] **Step 3:** สแกน: `.scan-view` = mon, `.scan-dim` `rgba(10,22,34,.55)`, `.scan-oval` ประ scan, `.scan-good .scan-oval` ทึบ scan; `FaceScanner.jsx` เพิ่ม `<g className="scan-corners">` path มุม L 4 มุมรอบวงรี (กว้าง 200 สูง 240 จากจุดกลาง 200,146) แสดงเฉพาะ `.scan-good` ผ่าน CSS; `.scan-progress li.on` = scan ขอบ scan-ink
- [ ] **Step 4:** styles.test (pages.css) + faceScanner.source.test PASS; ตรวจ `/live`, `/alerts`, `/history`, `/persons` (เปิดฟอร์มเพิ่ม + หน้าต่างสแกน: ไม่มีกล้องก็ต้องเห็นข้อความ error บนพื้นจอ), `/reports`, `/cameras`, `/users`, และรายละเอียดแจ้งเตือน; ตรวจสถานะไม่มีภาพ (`.feed-empty`, `.detail-noframe`) ด้วยกล้องที่ไม่มีสัญญาณ

### Task 6: เว็บมือถือ `/m`

**Files:** Modify `frontend/src/mobile/mobile.css`

- [ ] **Step 1:** `.m-strip` = mon + เส้นล่าง scan; `.m-tabs` = mon เส้นบน mon-line, `.m-tab.active` = ตัวอักษร #fff + ขีดบน 3px scan (แทนพื้นเหลือง), focus scan; `.m-chip-on` = mon/on-mon; `.m-alert` แบบตั๋ว Task 5; `.m-switch-on` = mon + track scan; `.m-radio-on` = scan-tint ขอบ scan-ink
- [ ] **Step 2:** หน้าจอ Blacklist `.m-takeover` = stop + ขอบ hazard บนล่าง (คงเดิม) + `.m-takeover-faces .face-thumb, .avatar` ใช้ `--bbox-color: #fff` ขนาดมุม 18px; `.m-takeover-more` = mon/scan; แถบ VIP = amber/mon
- [ ] **Step 3:** styles.test (mobile.css) PASS; ทั้งไฟล์ `npm test` PASS

### Task 7: PWA, favicon, ไอคอน

**Files:**
- Modify: `frontend/public/manifest.json`, `frontend/index.html`
- Create: `frontend/scripts/make_icons.py`
- Replace: `frontend/public/icons/{icon-192,icon-512,icon-maskable-512,apple-touch-icon}.png`
- Test: `frontend/src/theme.test.js` (เพิ่ม)

- [ ] **Step 1: เทสต์** `it("PWA ใช้สีจอ")`: manifest `theme_color` และ `background_color` = `#0A1622`; index.html `<meta name="theme-color" content="#0A1622">`; favicon data-URI ไม่มี `FFD200` → รัน → FAIL
- [ ] **Step 2:** แก้ manifest/index.html; favicon SVG = พื้น mon, เลนส์ฟ้า 2 วง, มุมกรอบ 4 มุมฟ้า
- [ ] **Step 3:** `make_icons.py` (Pillow, วาดที่ 4× แล้วย่อ LANCZOS): `draw_icon(size: int, pad: float) -> Image` พื้น `#0A1622`, มุม L ฟ้า `#38BDF8`, เลนส์วงนอก/วงใน; `pad` = 0.12 ปกติ, 0.22 สำหรับ maskable (พื้นที่ปลอดภัย 80%); บันทึก 192, 512, maskable 512, apple-touch 180 → รัน `../backend/.venv/Scripts/python.exe scripts/make_icons.py` แล้ว Read ภาพ 512 มาดู
- [ ] **Step 4:** `npm test` PASS

### Task 8: build, ตรวจจริง, ภาพหน้าจอ, commit

- [ ] **Step 1:** `npm test` + `npm run build` ผ่าน; สำรอง dist เดิมไป `<notes>/backup-2026-12-11/dist-civic/` แล้วใช้ dist ใหม่ (8000 เสิร์ฟจาก dist ทันที ไม่ต้องรีสตาร์ต; ตรวจว่า `index-*.js` ใหม่ถูกเสิร์ฟ)
- [ ] **Step 2:** ตรวจบน 8000 ด้วย admin, executive, security ที่ 1440 และ 375: ทุกหน้าใน spec 5.5, Tab คีย์บอร์ด, console ไม่มี error; ผู้ใช้ security/executive ที่ 375 ยังถูกพาไป `/m` เหมือนเดิม
- [ ] **Step 3:** ภาพหน้าจอ `docs/screenshots/2026-12-aicctv/`: 01-login, 02-dashboard, 03-live, 04-alerts, 05-persons, 06-scan, 07-reports, m-01-alerts, m-02-overview, m-03-takeover (ถ้าจับได้จาก simulator) ส่งให้ผู้ใช้
- [ ] **Step 4:** commit เฉพาะไฟล์ที่แก้ (`frontend/…`, `docs/superpowers/…`, `docs/screenshots/2026-12-aicctv/`) ข้อความ `feat(ui): AI + CCTV "จอเวรบนโต๊ะ" theme` ไม่ push; อัปเดตโน้ตใน shared notes folder
