# Civic Signal redesign + mobile `/m` + Web Push + HF deploy: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restyle every page of the Smart Pole web app in the "ป้ายเมือง" (civic signage) style. Add a phone section at `/m` for security guards (รปภ.) and executives (ผู้บริหาร), with Web Push. Ship a public demo on Hugging Face Spaces.

**Architecture:**
- The restyle keeps every existing CSS class name and replaces `styles.css` with focused files under `src/styles/`.
- `/m` is a second route tree in the same React app. It shares login, API and WebSocket.
- Push runs through a new `backend/app/push.py` (model, router, sender), triggered after an alert is created.
- The deploy exports only committed files (`git archive`) into a Docker Space. That Space runs uvicorn and the simulator.

**Tech Stack:**
- Frontend: React 18, Vite 5, react-router 6, `@fontsource/{anuphan,doto,ibm-plex-mono}`, vitest 2.
- Backend: FastAPI, SQLAlchemy, SQLite, pywebpush 2.5, pytest.
- Deploy: Hugging Face Spaces (Docker).

**Spec:** `docs/superpowers/specs/2026-12-09-civic-signal-mobile-push-design.md`

## Global Constraints

- All UI text is Thai. The only exceptions are names already used: Blacklist, VIP, CAM, Smart Pole.
- Keep every feature, every role rule (`ADMIN`, `VIEWERS`, `EXEC_OR_ADMIN`) and every WebSocket live update.
- Colors (spec §5):
  - `--concrete #ECEAE4`, `--paper #F7F6F2`, `--ink #111111`, `--ink-2 #55524B`, `--rule #CFCBC1`
  - `--signal #FFD200`: only as a fill, or as text on ink
  - `--stop #D62F28`, `--info #0B5BB5` (on ink: `#7FB2FF`), `--go #1F7A3D`
  - Every text/background pair is at least 4.5:1.
- Fonts:
  - Anuphan 400/500/600/700 for all text.
  - Doto 800/900 for LED counters only.
  - IBM Plex Mono 400/600 for times, IDs and table numbers.
  - All self-hosted. No Google Fonts link.
- Shapes:
  - Banned: gradients (the hazard stripe may use `repeating-linear-gradient`), glow, soft shadows, backdrop blur, purple/cyan neon.
  - Border radius 0–2px.
  - Respect `prefers-reduced-motion`.
- Do not touch `frontend/dist` except in a stage's "rebuild dist" step.
  - Before each rebuild, copy the old `dist` to `../side-session-notes/.../backup-2026-12-09/dist-<stage>`. The backup root is `C:\Users\user\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_68675fac-1b0e-4383-b100-fe4155bc996d\backup-2026-12-09`.
- Git:
  - Local commits on `ui-redesign` only. **Never `git push` to GitHub.**
  - End commit messages with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- The `smartpole` server on :8000 is shared.
  - Restart it (preview_stop/preview_start `smartpole`) only after backend edits, and only when the task says so.
  - Never start a second copy on :8000.
- Push payloads carry text only, never images. Default categories: `blacklist`. A subscription expires when its JWT expires (`JWT_HOURS=12`).
- Deadlines:
  - Stage 1 dist and screenshots by 12 Dec.
  - Stages 2–3 by 14 Dec.
  - Phone Push on the HF site by 16 Dec.
  - Freeze 17 Dec. Exam 19 Dec.

## Review Focus

1. **HF iframe:** `huggingface.co/spaces/...` shows the app in an iframe, where the service worker and Push fail. The Me page must detect `window.top !== window` and show a link to the direct `*.hf.space` URL. Owned by Task 12 (`pushSupport` test case `"iframe"`).
2. **Server timezone:** the HF container runs in UTC, so "today" and the hourly buckets shift by 7 hours. The Dockerfile must set `TZ=Asia/Bangkok` and install `tzdata`. Owned by Task 14 (the start script prints `date` and must show `+07`).
3. **iPhone not installed to Home Screen:** `PushManager` is missing. The Me page shows install steps, not an error. Owned by Task 12 (`pushSupport` test case `"ios-install"`).
4. **Audio blocked until a tap:** the takeover would be silent. Unlock the AudioContext on the first `pointerdown`. Owned by Task 9 (browser check: tap once, trigger an alert, hear the chime).
5. **Long Thai text at 360px:** long names or locations overflow cards and the LED strip. Wrap them or use ellipsis. Owned by Tasks 7–8 (browser check at 360×740 with the longest seeded name and location).

---

## File map

**Frontend (`frontend/`)**

| File | Action | Responsibility |
|---|---|---|
| `index.html` | modify | drop Google Fonts; `theme-color #111111`; new favicon; manifest + apple-touch-icon links (Task 12) |
| `package.json` | modify | add `@fontsource/*` deps; dev `vitest@^2`; script `"test": "vitest run"` |
| `src/main.jsx` | modify | import fonts, then `./styles/index.css` |
| `src/styles.css` | delete | replaced by the files below (Task 1) |
| `src/styles/index.css` | create | `@import` of the files below, in order |
| `src/styles/tokens.css` | create | custom properties from Global Constraints, font stacks, reduced motion |
| `src/styles/base.css` | create | reset, type, buttons, fields, tags, tables, panels, tabs, modal, empty, error, LED primitives (`.led`, `.led-num`) |
| `src/styles/shell.css` | create | `.shell .side .brand .nav* .side-foot .topbar .scrim .main .banner*` |
| `src/styles/login.css` | create | `.login*` |
| `src/styles/dashboard.css` | create | `.gate* .tally* .ga* .dash-grid .chart* .bar-* .pole-strip .lane* .cam*` |
| `src/styles/pages.css` | create | live, alerts/tickets, history, persons, reports, cameras, users, detail |
| `src/components/Layout.jsx` | modify | sign-plate brand, `→` active marker, "เปิดแบบมือถือ" link to `/m` |
| `src/pages/Login.jsx` | modify | signage art panel; post-login target; demo logins from API (Task 13) |
| `src/pages/Dashboard.jsx` | modify | LED-board markup; use `useDashboard` (Task 6) |
| `src/dashboardState.js` | create | pure reducers + `useDashboard(day)` hook |
| `src/chime.js` | create | `chime(category)` and `unlockAudio()`, moved out of `AlertBanner.jsx` |
| `src/mobile/route.js` | create | `isMobileRole`, `homeFor` |
| `src/mobile/MobileLayout.jsx` | create | LED strip, bottom tabs, `<Outlet/>`, `<Takeover/>` |
| `src/mobile/MOverview.jsx` `MAlerts.jsx` `MAlertDetail.jsx` `MMe.jsx` `Takeover.jsx` | create | screens, spec §7 |
| `src/mobile/mobile.css` | create | all `/m` styles (prefix `m-`) |
| `src/push.js` | create | Push client helpers (Task 12) |
| `public/manifest.json` `public/sw.js` `public/icons/*.png` | create | PWA (Task 12) |
| `src/App.jsx` | modify | `/m` routes; `logout` calls `disablePush()` first |
| `src/**/*.test.js` | create | vitest unit tests for pure helpers |

**Backend (`backend/`)**

| File | Action | Responsibility |
|---|---|---|
| `app/models.py` | modify | `PushSubscription` |
| `app/security.py` | modify | rename `_bearer` to `bearer`; add `token_expiry(token) -> datetime` |
| `app/push.py` | create | VAPID keys, `router` (`/api/push/*`), `build_payload`, `notify_alert` |
| `app/config.py` | modify | `VAPID_*`, `DEMO_MODE`, `SEED_*_PASSWORD` env |
| `app/main.py` | modify | include router; `BackgroundTasks` in `ingest_face`; mimetypes; `/api/public-config`; DEMO_MODE guards |
| `seed.py` | modify | passwords from `config.SEED_*_PASSWORD` |
| `requirements.txt` / `requirements-dev.txt` | modify / create | `pywebpush>=2.5` / `pytest>=8` |
| `tests/conftest.py` `tests/test_push.py` `tests/test_demo.py` | create | pytest with a temp SQLite DB |

**Deploy (`deploy/hf/`)**: `Dockerfile`, `start.sh`, `SPACE_README.md`, `export_space.py`, `README-th.md` (update guide), `secrets.local.env` (gitignored, generated).

**Repo:** `.gitignore` gets `backend/vapid.json`, `deploy/hf/out/` and `deploy/hf/secrets.local.env`. `C:\Users\user\OneDrive\Desktop\งานๆๆๆๆ\โปรเจ็คจบ\.claude\launch.json` gets a `smartpole-dev` entry.

---

## Stage 0

### Task 0: Checkpoint, tooling, dev server

**Files:** `.gitignore`, `frontend/package.json`, `../.claude/launch.json`

- [ ] **Step 1: Commit the previous design round as-is** (5 modified files, plus the spec and this plan). The message is `chore: snapshot navy/cyan redesign before civic-signal restyle`.
- [ ] **Step 2:** Add the three ignore lines to `.gitignore`.
- [ ] **Step 3:** `npm i @fontsource/anuphan@^5 @fontsource/doto@^5 @fontsource/ibm-plex-mono@^5` and `npm i -D vitest@^2`. Add the `"test": "vitest run"` script.
- [ ] **Step 4:** Add a launch entry `smartpole-dev` to `launch.json`:
  - `runtimeExecutable`: `npm`
  - `runtimeArgs`: `["run","dev","--prefix","C:/Users/user/OneDrive/Desktop/งานๆๆๆๆ/โปรเจ็คจบ/smartpole-webapp/frontend"]`
  - `port`: `5173`
- [ ] **Step 5:** Run `preview_start {name:"smartpole-dev"}`, log in as admin, open `/`. Expected: the app is unchanged, live counts tick, and the console has no errors.
- [ ] **Step 6:** Commit with message `chore: add font packages, vitest, dev server entry`.

## Stage 1: full-site restyle (dist + screenshots by 12 Dec)

### Task 1: Tokens, fonts, base elements, shell

**Files:** create `src/styles/{index,tokens,base,shell}.css`. Copy the old `styles.css` sections for login, dashboard and pages unchanged into `login.css`, `dashboard.css` and `pages.css` for now. Delete `src/styles.css`. Modify `src/main.jsx`, `index.html` and `src/components/Layout.jsx`.

**Interfaces:** Produces the CSS custom properties named in Global Constraints. Produces the LED primitives `.led` (ink panel, 2px ink border) and `.led-num` (Doto 900, tabular, color via `--led-color`), plus `.led-in`, `.led-out` and `.led-inside` (set `--led-color` to `--signal`, `#7FB2FF` and `--concrete`). Later tasks use these.

- [ ] **Step 1:** In `main.jsx`, import the fonts:
  - `@fontsource/anuphan/{400,500,600,700}.css`
  - `@fontsource/doto/{800,900}.css`
  - `@fontsource/ibm-plex-mono/{400,600}.css`

  Then import `./styles/index.css`.
- [ ] **Step 2:** In `index.html`, remove both `fonts.googleapis` links and set `theme-color` to `#111111`. Replace the favicon with a yellow `#FFD200` square, an ink pole and a 3-camera arm.
- [ ] **Step 3:** Write `tokens.css` and `base.css`. Rules:
  - Buttons: `.btn-primary` is a signal fill with ink text and a 2px ink border; `.btn` is a paper fill with a 2px ink border; `.btn-danger` is a stop fill with white text.
  - Focus ring: `outline: 3px solid var(--info); outline-offset: 2px`.
  - Tags: `.tag-blacklist` is a stop fill with white text; `.tag-vip` is a signal fill with ink text.
  - Tables use `--rule` hairlines and IBM Plex Mono numbers.
- [ ] **Step 4:** Write `shell.css`, and change `Layout.jsx` to match:
  - The sidebar is ink with concrete text.
  - The brand is a signal plate `SMART POLE` with the subtitle below it.
  - The active `.nav-link` is concrete with ink text and a leading `→`.
  - `.nav-badge` is a square stop badge.
  - `.live-*` show traffic-light dots (go / signal / stop).
  - Add a `NavLink` "เปิดแบบมือถือ" to `/m` in `.side-foot`. Keep every existing prop and handler.
  - `.banner-blacklist` is a stop fill with a hazard stripe at its bottom edge; `.banner-vip` is a signal fill with ink text.
- [ ] **Step 5: Verify** on dev :5173, logged in as admin, at 1440×900 and 390×844. Check every nav page renders, the shell is fully new, the console has no errors, and the mobile topbar and menu still open and close.
- [ ] **Step 6:** Commit with message `feat(ui): civic-signal tokens, fonts, base elements and shell`.

### Task 2: Login

**Files:** modify `src/pages/Login.jsx`, rewrite `src/styles/login.css`.

- [ ] **Step 1:** Replace the glowing-pole SVG with a flat signage panel:
  - An ink half with a yellow diamond warning sign. Inside it, a pictogram of an ink pole with three camera boxes, and a dashed counting line.
  - The caption copy stays: "กล้อง 3 ตัวบนเสาอัจฉริยะ" / "นับคนเข้า-ออก และแจ้งเตือนบุคคลเฝ้าระวังทันทีที่ตรวจพบ".
  - Remove the `linearGradient` defs.
- [ ] **Step 2:** The form sits on concrete. Show the demo-account line as a bordered "ticket" with mono usernames; keep its text unchanged in this task. At 390px wide, the art panel collapses to a 120px ink band above the form.
- [ ] **Step 3: Verify:** logging in works for admin, executive and security, a wrong password shows `.error-note`, and the console is clean at 1440 and 390.
- [ ] **Step 4:** Commit with message `feat(ui): civic-signal login`.

### Task 3: Dashboard LED board

**Files:** modify `src/pages/Dashboard.jsx` (markup inside `<section className="gate">` and `Tally` only), rewrite `src/styles/dashboard.css`.

**Interfaces:** `Tally({label, value, kind, sub})` keeps its signature. It renders `.tally.tally-{kind}` containing `.led-num.led-{kind}`. The flash behavior stays.

- [ ] **Step 1:** Build the `.gate-field` as one `.led` board with three columns:
  - `↑ เข้า` (in), `● อยู่ในพื้นที่` (inside), `↓ ออก` (out).
  - The label is Anuphan 600, 13px, in the column's LED color. The number is Doto at 64px (40px under 760px). The sub-text is concrete at 70% opacity.
  - Show the "เส้นนับเสมือน" `.gate-rule` as a 2px dashed `--signal` line under the numbers, with its label at the right.
  - `.gate-scan` is a 1px signal tick moving along the line, only when `isToday` and motion is allowed.
  - `.gate-alerts` become 3 signage plates: Blacklist (stop), VIP (signal) and รอรับทราบ (ink outline with a hazard-stripe top when > 0).
- [ ] **Step 2:** Restyle the chart:
  - `.bar-in` is signal with a 1px ink stroke; `.bar-out` is info.
  - `.gate-line` is a 2px ink line; `.now-col` is a 6% ink fill; axis text is IBM Plex Mono 11px.
  - Camera tiles get viewfinder-free square frames with a 2px ink border. The status plate is go or stop.
- [ ] **Step 3: Verify** with the simulator running. The numbers flash on change, the hourly bars grow, a new alert appears in the feed, and the day picker still works (prev/next/date/วันนี้). The console is clean at 1440 and 390.
- [ ] **Step 4:** Commit with message `feat(ui): dashboard LED board`.

### Task 4: All other pages

**Files:** rewrite `src/styles/pages.css`. JSX changes are allowed only where a class is missing for the new look; none are expected.

- [ ] **Step 1:** Live view:
  - `.live-cell` has a 2px ink frame and an ink caption bar in mono (`CAM 1 · ขาเข้า`).
  - `.feed-live` is a stop dot with "สด".
  - `.feed-nosignal` is a hazard stripe with "ไม่มีสัญญาณ".
- [ ] **Step 2:** Alerts and tickets:
  - `.ticket` is a paper card with a 2px ink border. `.ticket-blacklist` adds a 6px stop left bar; `.ticket-vip` a signal one. `.ticket-done` drops to 60% opacity with a strike-through on the status only.
  - `.tabs` look like signage tabs: the active one is ink with concrete text.
- [ ] **Step 3:** History, persons, reports, cameras, users and modals:
  - Tables use `--rule`. Filters sit on paper.
  - `.person-*` cards follow the ticket rules.
  - `.compare*` and `.detail*` use the ink-framed media.
  - `.modal` is paper with a 2px ink border, `.modal-backdrop` is `rgba(17,17,17,.55)`, and `.role-*` are plates.
- [ ] **Step 4: Verify** each page as admin at 1440 and 390, with the console clean:
  - Alerts: ack from a ticket, the tab counts update, and the banner disappears on `alert_ack`.
  - History: filters and pager.
  - Persons: add/edit modal opens and closes.
  - Reports: CSV link.
  - Cameras and users: edit modals.
  - Then log in as security and confirm it sees no reports/persons/cameras/users links.
- [ ] **Step 5:** Commit with message `feat(ui): civic-signal data pages`.

### Task 5: Stage 1 release

- [ ] **Step 1:** Run a contrast check: compute ratios for every token pair used as text on a background, with a script in the scratchpad. Expected: all ≥ 4.5.
- [ ] **Step 2:** Back up `dist` to `dist-stage0`, run `npm run build`, and reload :8000. Expected: the new look is served from :8000, and the console is clean as admin, executive and security.
- [ ] **Step 3:** Take 1440×900 screenshots of the dashboard, live, alerts, persons and login into `docs/screenshots/2026-12-civic/`. Send them to the user and remind them about slide 6 and the report book (due 15 Dec).
- [ ] **Step 4:** Commit with message `feat(ui): civic-signal restyle complete (stage 1)`. Include the screenshots.

## Stage 2: `/m` mobile site with in-page alerts

### Task 6: Extract dashboard state

**Files:** create `src/dashboardState.js` and `src/dashboardState.test.js`; modify `src/pages/Dashboard.jsx`.

**Interfaces (produces):**
- `applyCount(d: Dash, e: CountEvent): Dash` sets `in`, `out` and `inside` from `e`, adds 1 to `hourly[e.hour][e.direction]` and to the matching camera's `count`, and sets that camera online.
- `applyAlert(d: Dash, a: Alert): Dash` prepends to `latest_alerts` (keeping 8), and adds 1 to `alerts[a.person.category]` and to `alerts.pending`.
- `applyAck(d: Dash, a: Alert): Dash` replaces the alert in `latest_alerts`, and lowers `pending` by 1 only if that alert was in the list and unacknowledged, never below 0.
- `useDashboard(day: string): {data, error, isToday, reload}` holds today's 30-second refresh and the three `useLive` subscriptions, ignoring count/alert events when `!isToday`.

Moving the logic is an exact move of the current `Dashboard.jsx` code.

- [ ] **Step 1: Write the tests:**
  - `applyCount` increments hour 9 "in" and camera 1's count.
  - `applyAlert` caps the list at 8 and increments `blacklist` and `pending`.
  - `applyAck` on an unacknowledged listed alert lowers `pending` 3→2.
  - `applyAck` on an unlisted alert keeps `pending` at 3.
  - `applyAck` never goes below 0.
- [ ] **Step 2:** Run `npm test`. Expected: FAIL (module missing).
- [ ] **Step 3:** Implement `dashboardState.js` and switch `Dashboard.jsx` to `useDashboard`.
- [ ] **Step 4:** Run `npm test`. Expected: PASS. Then a browser check that dashboard live updates are unchanged.
- [ ] **Step 5:** Commit with message `refactor: extract dashboard live state`.

### Task 7: `/m` routes, layout and overview

**Files:** create `src/mobile/route.js`, `src/mobile/route.test.js`, `src/mobile/MobileLayout.jsx`, `src/mobile/MOverview.jsx` and `src/mobile/mobile.css`; modify `src/App.jsx` and `src/pages/Login.jsx`.

**Interfaces (produces):**
- `isMobileRole(role: string): boolean` is true for `security` and `executive`.
- `homeFor(user: {role}, width: number): "/m" | "/"` returns `/m` when `isMobileRole` holds and `width <= 760`.
- `mobileHome(role): "/m/alerts" | "/m/overview"` returns `/m/alerts` for security and `/m/overview` otherwise.

**Routes:** add `/m` under `RequireRole` with no role restriction: index redirects to `mobileHome(user.role)`, plus `alerts`, `alerts/:id`, `overview` and `me`. `/login` redirects a logged-in user to `homeFor(user, window.innerWidth)`.

- [ ] **Step 1: Write the `route.test.js` cases:**
  - `homeFor({role:"security"},390)` is `"/m"`.
  - `homeFor({role:"executive"},1440)` is `"/"`.
  - `homeFor({role:"admin"},390)` is `"/"`.
  - `mobileHome("security")` is `"/m/alerts"`.
  - `mobileHome("admin")` is `"/m/overview"`.
- [ ] **Step 2:** Run `npm test`. Expected: FAIL.
- [ ] **Step 3:** Implement `route.js`, the routes and the Login redirect.
- [ ] **Step 4:** Run `npm test`. Expected: PASS.
- [ ] **Step 5: `MobileLayout`.**
  - It calls `connectLive()` on mount.
  - Top: a sticky `.led` strip showing `เข้า · อยู่ในพื้นที่ · ออก` from `useDashboard(todayISO())`, in Doto at 28px.
  - Bottom: a fixed tab bar (แจ้งเตือน with the pending count badge, ภาพรวม, ฉัน), each target at least 56px tall, honoring `env(safe-area-inset-bottom)`.
  - Then `<Outlet/>`.
- [ ] **Step 6: `MOverview`.**
  - The LED board, the same 3 plates as the dashboard, and `HourlyMirror` (full width).
  - A camera list: name, location, online/offline plate, count.
  - A link "ดูภาพสด (เว็บเต็ม)" to `/live`.
- [ ] **Step 7: Verify** at 390×844 and 360×740 as executive. Login lands on `/m/overview`, the LED strip updates live, there is no horizontal scroll, and the longest seeded location wraps. The console is clean.
- [ ] **Step 8:** Commit with message `feat(mobile): /m shell and overview`.

### Task 8: Mobile alerts list and detail

**Files:** create `src/mobile/MAlerts.jsx` and `src/mobile/MAlertDetail.jsx`; modify `mobile.css`.

- [ ] **Step 1: `MAlerts`.**
  - Chips: ทั้งหมด / Blacklist / VIP.
  - Data: `GET /api/alerts?limit=50&category=…`, sorted so unacknowledged items come first.
  - It prepends on `useLive("alert")` and replaces on `useLive("alert_ack")`.
  - Card: `FaceThumb` plus `Avatar`, name, `Tag`, `{camera_name} · {fmtTime} น. · ตรงกัน {round(sim*100)}%`, and a full-width "รับทราบ" button (min-height 48px) that calls `POST /api/alerts/{id}/ack`. Acknowledged cards show "รับทราบแล้ว".
  - Tapping a card goes to `/m/alerts/:id`.
  - The empty state reads "ยังไม่มีการแจ้งเตือน".
- [ ] **Step 2: `MAlertDetail`.**
  - Find the alert in the `/api/alerts?limit=200` result by id; if it's missing, show `Empty` with "ไม่พบการแจ้งเตือนนี้".
  - Show the full frame (`frame_url`), face vs watchlist photo, `person.note`, camera location, time, similarity, the ack button, and back.
- [ ] **Step 3: Verify** at 390 as security:
  - Acknowledging on the phone width updates the desktop `/alerts` tab in a second tab via `alert_ack`.
  - Filter chips work.
  - Long names ellipsize.
  - The console is clean.
- [ ] **Step 4:** Commit with message `feat(mobile): alerts list and detail`.

### Task 9: Takeover, Me page (no Push yet), Stage 2 release

**Files:** create `src/chime.js`, `src/mobile/Takeover.jsx` and `src/mobile/MMe.jsx`; modify `src/components/AlertBanner.jsx` to import `chime`.

**Interfaces:**
- `chime(category: "blacklist"|"vip"): void`. The body moves out of `AlertBanner`.
- `unlockAudio(): void` creates or resumes the shared AudioContext. It is attached once via `pointerdown` in `MobileLayout`.

- [ ] **Step 1: `Takeover`.**
  - On `useLive("alert")`:
    - **Blacklist:** a fixed full-screen stop layer with a hazard stripe top and bottom. It shows "พบบุคคลในรายชื่อ Blacklist", the face, name, camera, time, "รับทราบ" (acks, then closes) and "ดูรายละเอียด" (navigates). It also runs `navigator.vibrate?.([300,100,300,100,600])` and `chime("blacklist")`.
    - **VIP:** a signal strip at the top, `vibrate?.(200)`, `chime("vip")`, auto-hide after 20 s.
  - It closes on `alert_ack` for the same id.
  - Several alerts queue; it shows the newest and a count "+N".
- [ ] **Step 2: `MMe`.** Show `full_name`, `ROLE_LABEL`, a "เปิดเว็บเต็ม" link to `/`, and "ออกจากระบบ". Leave a placeholder section heading "การแจ้งเตือนบนมือถือ"; Task 12 fills it.
- [ ] **Step 3: Verify** as security at 390. Tap once (this unlocks audio). Wait for a simulator Blacklist alert: the takeover appears with sound, ack closes it, and the desktop tab shows it acknowledged. Also check that VIP auto-hides, and that the full-site `AlertBanner` still chimes. The console is clean.
- [ ] **Step 4: Release.** Back up `dist` to `dist-stage1`, run `npm run build`, and check :8000 `/m` from this laptop. Send the user 390px screenshots of `/m/alerts`, the takeover, `/m/overview` and `/m/me`.
- [ ] **Step 5:** Commit with message `feat(mobile): blacklist takeover, me page (stage 2)`.

## Stage 3: PWA + Push (tested on localhost with internet)

### Task 10: Push backend: model, keys, subscribe API

**Files:** create `backend/app/push.py`, `backend/requirements-dev.txt`, `backend/tests/conftest.py` and `backend/tests/test_push.py`. Modify `backend/app/models.py`, `backend/app/security.py`, `backend/app/config.py`, `backend/app/main.py` and `backend/requirements.txt`.

**Interfaces (produces):**
- `PushSubscription` (table `push_subscriptions`) has these columns:
  - `id` int pk
  - `user_id` fk users
  - `endpoint` String(500), unique
  - `p256dh` String(200)
  - `auth` String(100)
  - `categories` String(20), default `"blacklist"`
  - `user_agent` String(200), default `""`
  - `expires_at` DateTime
  - `created_at` DateTime
- `security.token_expiry(token: str) -> datetime | None` returns the naive local datetime of the JWT `exp`, or None if the token is invalid.
- `config`:
  - `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`: env, default `""`.
  - `VAPID_SUBJECT`: env, default `"https://smartpole.local"`.
  - `VAPID_FILE = BASE_DIR / "vapid.json"`.
- `push.vapid_keys() -> tuple[str, str]` returns `(public_b64url, private_b64url)`. It prefers env, then the file, and otherwise generates a P-256 key pair with `cryptography`, writes the file, and returns it.
- `push.AVAILABLE: bool` is True if `from pywebpush import webpush, WebPushException` succeeded.
- `push.router` is an `APIRouter(prefix="/api/push")`. Every route uses `VIEWERS`.
  - `GET /key` returns `{"available": AVAILABLE, "public_key": str}`.
  - `POST /subscribe` takes `{subscription: {endpoint, keys: {p256dh, auth}}, categories: "blacklist"|"blacklist,vip"}`. It upserts by endpoint, sets `user_id` to the current user and `expires_at` to `token_expiry(bearer token)`, and returns `{"ok": true, "expires_at": iso}`.
  - `DELETE /subscribe` takes `{endpoint}`. It deletes the subscription only if it belongs to the current user and returns `{"ok": true}`.
  - `POST /test` sends "ทดสอบการแจ้งเตือน" to the caller's own unexpired subscriptions and returns `{"sent": n}`. If `not AVAILABLE` it returns 503 with "ระบบแจ้งเตือนยังไม่พร้อมใช้งานบนเซิร์ฟเวอร์นี้".

- [ ] **Step 1: Install.** Run `.venv/Scripts/python -m pip install "pywebpush>=2.5" "pytest>=8"`.
  - If pywebpush cannot install on Python 3.14 (no aiohttp/cryptography wheel), stop and tell the user. Do not build from source, and do not change Python.
  - Add `pywebpush>=2.5` to `requirements.txt` and `pytest>=8` to `requirements-dev.txt`.
- [ ] **Step 2: `conftest.py`.**
  - Before importing `app.main`, set `DATABASE_URL` to `sqlite:///<tmp_path>/t.db`. Also set `VAPID_PUBLIC_KEY` and `VAPID_PRIVATE_KEY` to a generated pair, so tests never write `vapid.json`.
  - Provide fixtures `client` (TestClient), `seeded` and `token(role)`.
  - `seeded` creates rows directly with `hash_password`: 3 users (admin, executive, security), 3 cameras (1 and 2 in, 3 out), 1 blacklist person with a `FaceEmbedding` from `fakevec.person_vector(1)`, and 1 VIP person. Never import `seed.py`, because it runs on import.
- [ ] **Step 3: Write the failing tests:**
  - `test_key_returns_public_key`
  - `test_subscribe_upserts_by_endpoint`: subscribe twice with the same endpoint gives 1 row, with `categories` updated.
  - `test_subscribe_sets_expiry_from_token`: `expires_at` is within 60 s of now+12h.
  - `test_unsubscribe_only_own`: security cannot delete executive's endpoint, and the row stays.
  - `test_subscribe_requires_login`: 401 without a token.
- [ ] **Step 4:** Run `.venv/Scripts/python -m pytest tests -q`. Expected: FAIL.
- [ ] **Step 5:** Implement. In `main.py`, add `app.include_router(push.router)` and `mimetypes.add_type("application/javascript", ".js")`, and add `mimetypes.add_type("application/manifest+json", ".webmanifest")` before the StaticFiles mount.
- [ ] **Step 6:** Run pytest. Expected: PASS.
- [ ] **Step 7:** Commit with message `feat(push): subscription model and API`.

### Task 11: Send Push on new alerts

**Files:** modify `backend/app/push.py`, `backend/app/main.py` and `backend/tests/test_push.py`.

**Interfaces:**
- `push.build_payload(alert: dict) -> dict` returns `{"title", "body", "url", "tag", "category", "alert_id"}`:
  - `title` is `"พบบุคคลในรายชื่อ Blacklist"` for blacklist and `"บุคคลสำคัญ (VIP) มาถึง"` for VIP.
  - `body` is `f"{full_name} · {camera_name} · {HH:MM} น."`.
  - `url` is `f"/m/alerts/{alert_id}"` and `tag` is `f"alert-{alert_id}"`.
  - It has no keys that contain URLs to `/media`.
- `push.send_one(sub: PushSubscription, payload: dict) -> int` returns an HTTP status code. It wraps `webpush(subscription_info, json.dumps(payload, ensure_ascii=False), vapid_private_key, vapid_claims={"sub": VAPID_SUBJECT}, ttl=300)`. A `WebPushException` returns its `response.status_code`, or 0.
- `push.notify_alert(alert: dict) -> int` opens its own `SessionLocal`. It selects subscriptions where `expires_at > now` and the alert's category is in `categories.split(",")`, then calls `send_one` for each. It deletes rows that returned 404/410 and returns the sent count. It never raises (log and continue).
- In `ingest_face`, add the parameter `background: BackgroundTasks`, and after the broadcast call `background.add_task(push.notify_alert, out)`, but only if `push.AVAILABLE`.

- [ ] **Step 1: Write the failing tests** (monkeypatch `push.send_one`):
  - `test_payload_has_no_image_urls`: no value in the payload contains `"/media/"`.
  - `test_blacklist_alert_pushes_to_blacklist_subscribers`: a security sub with `"blacklist"` gets 1 call.
  - `test_vip_alert_skips_blacklist_only_subs`: no call.
  - `test_expired_subscription_skipped`: set `expires_at` in the past; no call.
  - `test_gone_subscription_deleted`: `send_one` returns 410; the row is gone.
  - `test_push_failure_does_not_break_ingest`: `send_one` raises; `/api/ingest/face` still returns `matched: true` and the alert exists.
  - `test_cooldown_means_one_push`: two faces of the same person within 300 s give 1 call.
- [ ] **Step 2:** Run pytest. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run pytest. Expected: PASS.
- [ ] **Step 5:** Restart `smartpole` (preview_stop, then preview_start `smartpole`). Check that the simulator keeps posting without errors (its output file shows no tracebacks) and that :8000 still serves.
- [ ] **Step 6:** Commit with message `feat(push): notify subscribers on new alerts`.

### Task 12: PWA, client Push, Me page controls, Stage 3 release

**Files:**
- Create `public/manifest.json`, `public/sw.js`, `public/icons/{icon-192,icon-512,icon-maskable-512,apple-touch-icon}.png` (generated once with a throwaway PIL script in the scratchpad), `src/push.js` and `src/push.test.js`.
- Modify `index.html`, `src/mobile/MMe.jsx` and `src/App.jsx`.

**Interfaces (produces):**
- `pushSupport(env: {hasSW: bool, hasPush: bool, inIframe: bool, isIOS: bool, standalone: bool, secure: bool}) -> "ok"|"iframe"|"insecure"|"ios-install"|"unsupported"`. Checks run in this order: `inIframe`, then `!secure`, then `isIOS && !standalone`, then `!hasSW || !hasPush`, then `"ok"`.
- `urlBase64ToUint8Array(s: string) -> Uint8Array`.
- `pushState() -> Promise<"unsupported"|"denied"|"off"|"on">`.
- `enablePush(categories) -> Promise<void>` registers `/sw.js`, requests permission, subscribes with the key from `/api/push/key`, and POSTs `/api/push/subscribe`.
- `disablePush() -> Promise<void>` unsubscribes the browser, then DELETEs on the server. It is best-effort and never throws.
- `sendTestPush() -> Promise<number>`.

- [ ] **Step 1: Write the `push.test.js` cases:**
  - `pushSupport` returns `"iframe"` when `inIframe`, even if everything else is ok.
  - It returns `"ios-install"` for iOS when not standalone.
  - It returns `"insecure"` when `!secure`.
  - It returns `"ok"` when everything is true and not iOS.
  - `urlBase64ToUint8Array("AQID")` returns `[1,2,3]`.
- [ ] **Step 2:** Run `npm test`. Expected: FAIL.
- [ ] **Step 3:** Implement `push.js`.
- [ ] **Step 4:** Run `npm test`. Expected: PASS.
- [ ] **Step 5:** `sw.js` handles only two events:
  - `push`: `showNotification(title, {body, tag, data:{url}, icon:"/icons/icon-192.png", badge:"/icons/icon-192.png", requireInteraction: category==="blacklist"})`.
  - `notificationclick`: focus an existing `/m` client and navigate it to `data.url`, or `openWindow(data.url)`.

  No `fetch` handler.

  `manifest.json`: `name` "Smart Pole", `short_name` "SmartPole", `start_url` "/m", `scope` "/", `display` "standalone", `theme_color` "#111111", `background_color` "#ECEAE4", and the icons. Link it from `index.html`, along with `apple-touch-icon`.
- [ ] **Step 6: Me page section "การแจ้งเตือนบนมือถือ".** Its contents follow `pushSupport`:
  - `"iframe"`: a link "เปิดเว็บแบบเต็มหน้าเพื่อเปิดการแจ้งเตือน" to `location.href` with `target="_top"`.
  - `"ios-install"`: 3 steps (แชร์ → เพิ่มไปยังหน้าจอโฮม → เปิดจากไอคอน).
  - `"insecure"`: "ต้องเปิดผ่าน https" text.
  - `"ok"`: a toggle "เปิดการแจ้งเตือน", a radio "Blacklist เท่านั้น" / "Blacklist + VIP", and a "ทดสอบแจ้งเตือน" button.
  - The `denied` state shows how to re-allow in browser settings.
- [ ] **Step 7:** In `App.jsx`, `logout` becomes `disablePush().finally(() => { session.clear(); disconnectLive(); setUser(null); })`.
- [ ] **Step 8: Verify on localhost** (dev :5173 proxies `/api`; `sw.js` is served from `public/`):
  - In the browser pane, check `navigator.serviceWorker.register('/sw.js')` resolves and `pushSupport` gives `"ok"` or `"unsupported"`. Record which.
  - If the pane supports Push: enable, test, and check that a notification arrives.
  - If not, check through the API that a subscription row exists after enabling in a Push-capable context, or report honestly that the end-to-end Push test waits for Task 15.
  - Logout removes the row.
  - The console is clean.
- [ ] **Step 9: Release.** Back up `dist` to `dist-stage2` and run `npm run build`. Then check `curl -I :8000/sw.js` shows `application/javascript` and `curl -I :8000/manifest.json` shows a JSON type.
- [ ] **Step 10:** Commit with message `feat(push): PWA, client push, me controls (stage 3)`.

## Stage 4: public demo on Hugging Face Spaces (phone Push by 16 Dec)

### Task 13: Demo mode and public config

**Files:** modify `backend/app/config.py`, `backend/app/main.py`, `backend/seed.py` and `src/pages/Login.jsx`; create `backend/tests/test_demo.py`.

**Interfaces:**
- `config.DEMO_MODE: bool` is `os.getenv("DEMO_MODE") == "1"`.
- `config.SEED_PASSWORDS: dict[str,str]` holds `admin`, `executive` and `security`, from env `SEED_ADMIN_PASSWORD`, `SEED_EXEC_PASSWORD` and `SEED_SECURITY_PASSWORD`. The defaults are today's `admin123`, `exec123` and `security123`.
- `GET /api/public-config` (no auth) returns `{"demo_mode": bool, "demo_logins": [{"role", "username", "password"}]}`. Outside demo mode it lists all 3 roles; in demo mode, only executive and security.
- In demo mode, these return 403 with "ปิดไว้ในเว็บสาธิต": `POST /api/persons/{id}/photo` and `POST`/`PUT`/`DELETE /api/users*`. Photos only enter through `/photo`, so person text edits stay allowed.

- [ ] **Step 1: Write the failing tests:**
  - `test_public_config_local_lists_three`
  - `test_public_config_demo_hides_admin`
  - `test_demo_blocks_photo_upload`
  - `test_demo_blocks_user_changes`
  - `test_demo_allows_ack`

  Toggle with `monkeypatch.setattr(config, "DEMO_MODE", True)`.
- [ ] **Step 2:** Run pytest. Expected: FAIL.
- [ ] **Step 3:** Implement. `Login.jsx` renders `demo_logins` as "บัญชีทดลอง: user / pass, …" from the API. If the call fails, it falls back to hiding the line.
- [ ] **Step 4:** Run pytest. Expected: PASS. Then a browser check that the login line is unchanged locally.
- [ ] **Step 5:** Commit with message `feat(demo): demo mode, public config, seed passwords from env`.

### Task 14: Space container and export

**Files:** create `deploy/hf/Dockerfile`, `deploy/hf/start.sh`, `deploy/hf/SPACE_README.md`, `deploy/hf/export_space.py` and `deploy/hf/README-th.md`.

**Interfaces:**
- `export_space.py [--out deploy/hf/out/space]`:
  - Runs `git archive HEAD` into the out dir. That way only committed files go, so no db, media, models or .venv.
  - Copies `Dockerfile` and `start.sh` to the out root, and `SPACE_README.md` to `README.md`.
  - Fails if any file under the out dir matches `*.db`, `media/`, `*.onnx`, `*.pt` or `vapid.json`.
  - Prints the file list and total size.
- `Dockerfile`, multi-stage:
  - `node:20-slim` runs `npm ci` and `npm run build` in `frontend/`.
  - `python:3.12-slim` does `apt-get install -y --no-install-recommends tzdata libglib2.0-0`, sets `ENV TZ=Asia/Bangkok DEMO_MODE=1 PYTHONUNBUFFERED=1`, creates user 1000, copies `backend/` and the built `frontend/dist` with `--chown=1000`, runs `pip install -r backend/requirements.txt`, then `EXPOSE 7860` and `CMD ["bash","start.sh"]`.
- `start.sh`:
  - Runs `date` (the log must show `+07`), then `cd backend`, then `python seed.py --force`.
  - Starts `python simulator.py --url http://127.0.0.1:7860 &` after `curl` reports the server is up.
  - Runs `exec uvicorn app.main:app --host 0.0.0.0 --port 7860`.
- `SPACE_README.md` frontmatter: `title: Smart Pole Demo`, `sdk: docker`, `app_port: 7860`, `pinned: false`. The body is a Thai paragraph:
  - Demo with simulated data only.
  - No real face data.
  - The direct link `https://<owner>-<space>.hf.space/m` is for mobile Push.

- [ ] **Step 1:** Write the files. Run `python deploy/hf/export_space.py`. Expected: the forbidden-file check passes, and the list contains `Dockerfile`, `README.md`, `start.sh`, `backend/app/*.py` and `frontend/src/**`.
- [ ] **Step 2:** Run a local smoke test of `start.sh` logic without Docker (no Docker on this laptop), in the venv against port 7861 with a temp `DATABASE_URL` and `DEMO_MODE=1`. Expected:
  - `/api/public-config` shows only executive and security.
  - The dashboard counts rise within 30 s.
  - The process is stopped afterwards.
- [ ] **Step 3: Generate `deploy/hf/secrets.local.env`** (gitignored) with fresh values. Never print the values in chat; tell the user the file path.
  - `JWT_SECRET` and `PIPELINE_API_KEY`: `secrets.token_urlsafe(32)`.
  - A new VAPID pair, with `VAPID_SUBJECT=https://<space-host>`; the host is filled in Task 15.
  - Three `SEED_*_PASSWORD` values.
  - `DEMO_MODE=1`.
- [ ] **Step 4: Write `README-th.md`.** Cover:
  - How to update the online site: commit, run `export_space.py`, then `git push` in `deploy/hf/out/space`.
  - How to change secrets.
  - How to wake the Space.
  - How to turn on Push on Android and iPhone.
- [ ] **Step 5:** Commit with message `feat(deploy): hugging face space export`.

### Task 15: Deploy and phone Push (needs the user)

- [ ] **Step 1 (user):** The user creates a free Hugging Face account and a Docker Space (suggested name `smartpole-demo`, public). Then they run `hf auth login` in their own terminal and paste a write token themselves. Claude never sees or types it.
- [ ] **Step 2 (user):** The user pastes each line of `secrets.local.env` into Space → Settings → Variables and secrets as **Secrets**. Before that, Claude fills `VAPID_SUBJECT` with the real `https://<owner>-smartpole-demo.hf.space`.
- [ ] **Step 3 (Claude, after the user's explicit OK on the printed file list):** Re-run `export_space.py`. Then, in `out/space`, run `git init`, `git remote add space https://huggingface.co/spaces/<owner>/smartpole-demo`, commit, and `git push space HEAD:main --force` (the first push replaces the Space template).
- [ ] **Step 4:** Watch the Space build log until it is "Running".
  - On a build failure, fix in the repo, commit, then re-export and push.
  - Check the log shows `+07` from `date`.
- [ ] **Step 5: Verify** at `https://<owner>-smartpole-demo.hf.space`:
  - Login with the demo security account.
  - `/m` live counts move.
  - A Blacklist takeover appears.
  - `/api/public-config` hides admin.
  - The photo upload returns 403.
  - The console is clean.
- [ ] **Step 6 (user + Claude):** On a team phone:
  - Android Chrome: open `/m/me`, then เปิดการแจ้งเตือน, then ทดสอบแจ้งเตือน. The notification arrives.
  - Lock the screen and wait for a simulator Blacklist alert. It arrives, and tapping opens `/m/alerts/{id}`.
  - iPhone: add to the Home Screen first, then the same steps.
- [ ] **Step 7:** Hand the user the public URL, `/m` URL and update guide. Note that the online site uses the new admin password from the secrets file. Update `side-session-notes/.../redesign-status.md`.
- [ ] **Step 8:** Commit any fixes with message `chore(deploy): hf space live`. Only push to the HF Space remote, never to GitHub.

## After Stage 4 (by 17 Dec)

- Freeze. Write a 10-line exam-day checklist in `deploy/hf/README-th.md` covering:
  - Wake the Space 10 minutes before the exam.
  - Phone already subscribed.
  - The laptop runs the local site plus the simulator as a backup.
  - Have the Cloudflare Tunnel fallback ready. It needs a separate OK to download `cloudflared`.
