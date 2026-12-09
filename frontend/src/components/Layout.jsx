import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../App";
import { api, ROLE_LABEL } from "../api";
import { connectLive, useLive, useLiveStatus } from "../live";
import AlertBanner from "./AlertBanner";

// 24×24 stroke icons (drawn with currentColor so they follow the link state)
const ICON = {
  dash: "M4 16a8 8 0 1 1 16 0 M12 16l3.5-4.5 M3 20h18",
  live: "M3 7.5A1.5 1.5 0 0 1 4.5 6h10A1.5 1.5 0 0 1 16 7.5v9a1.5 1.5 0 0 1-1.5 1.5h-10A1.5 1.5 0 0 1 3 16.5z M16 10.5l5-3v9l-5-3",
  alert: "M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 1.5h-15z M10 20.5a2 2 0 0 0 4 0",
  history: "M12 4a8 8 0 1 1-7.4 5 M4 4v5h5 M12 8v4.5l3 2",
  report: "M4 20h16 M6.5 16v-5 M11 16V6 M15.5 16v-7 M20 16V9",
  persons: "M3 8V4h4 M17 4h4v4 M21 16v4h-4 M7 20H3v-4 M12 12.5a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M7 18a5 5 0 0 1 10 0",
  cameras: "M12 21V9 M6 9h12 M12 6.5a1.75 1.75 0 1 0 0-3.5 1.75 1.75 0 0 0 0 3.5z M5 9v3h3V9 M16 9v3h3V9",
  users: "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M3.5 19a5.5 5.5 0 0 1 11 0 M16.5 11.5a2.5 2.5 0 1 0 0-5 M16 14.2a4.5 4.5 0 0 1 4.5 4.8",
};

const NAV = [
  { to: "/", label: "แดชบอร์ด", icon: "dash", end: true },
  { to: "/live", label: "ภาพสดจากกล้อง", icon: "live" },
  { to: "/alerts", label: "การแจ้งเตือน", icon: "alert", badge: true },
  { to: "/history", label: "ประวัติการตรวจพบ", icon: "history" },
  { to: "/reports", label: "รายงาน", icon: "report", roles: ["admin", "executive"] },
  { to: "/persons", label: "รายชื่อเฝ้าระวัง", icon: "persons", roles: ["admin", "executive"] },
  { to: "/cameras", label: "กล้อง", icon: "cameras", roles: ["admin"] },
  { to: "/users", label: "ผู้ใช้งาน", icon: "users", roles: ["admin"] },
];

const LIVE_TEXT = { online: "เชื่อมต่อแบบเรียลไทม์", connecting: "กำลังเชื่อมต่อ…", offline: "ขาดการเชื่อมต่อ" };

export default function Layout() {
  const { user, logout } = useAuth();
  const live = useLiveStatus();
  const [pending, setPending] = useState(0);
  const [open, setOpen] = useState(false);
  const loc = useLocation();

  const refreshPending = () =>
    api("/api/alerts?acknowledged=false&limit=1").then((r) => setPending(r.total)).catch(() => {});

  useEffect(() => { connectLive(); refreshPending(); }, []);
  useEffect(() => setOpen(false), [loc.pathname]);
  useLive("alert", refreshPending);
  useLive("alert_ack", refreshPending);

  return (
    <div className="shell">
      <aside className={`side ${open ? "side-open" : ""}`}>
        <div className="brand">
          <div className="brand-plate">
            {/* pictogram: the pole with its three cameras */}
            <svg width="26" height="30" viewBox="0 0 26 30" aria-hidden="true" fill="currentColor">
              <rect x="11.5" y="4" width="3" height="26" />
              <rect x="1" y="4" width="24" height="3" />
              <rect x="1" y="7" width="5" height="4" />
              <rect x="10.5" y="7" width="5" height="4" />
              <rect x="20" y="7" width="5" height="4" />
            </svg>
            <strong>Smart Pole</strong>
          </div>
          <span>ระบบเฝ้าระวังทางเข้า-ออก</span>
        </div>

        <nav className="nav" aria-label="เมนูหลัก">
          {NAV.filter((n) => !n.roles || n.roles.includes(user.role)).map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className="nav-link">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d={ICON[n.icon]} /></svg>
              <span className="nav-label">{n.label}</span>
              {n.badge && pending > 0 && <span className="nav-badge" aria-label={`รอรับทราบ ${pending} รายการ`}>{pending}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="side-foot">
          <NavLink to="/m" className="side-link">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 2.5h10v19H7z M10.5 18.5h3" /></svg>
            เปิดแบบมือถือ
          </NavLink>
          <p className={`live live-${live}`}><span className="live-dot" />{LIVE_TEXT[live]}</p>
          <div className="me">
            <strong>{user.full_name}</strong>
            <span>{ROLE_LABEL[user.role]} ({user.username})</span>
          </div>
          <button className="btn btn-ghost-dark" onClick={logout}>ออกจากระบบ</button>
        </div>
      </aside>

      <div className="topbar">
        <button className="icon-btn" onClick={() => setOpen((o) => !o)} aria-label="เปิดเมนู" aria-expanded={open}>☰</button>
        <strong>Smart Pole</strong>
        {pending > 0 && <NavLink to="/alerts" className="nav-badge">{pending}</NavLink>}
      </div>
      {open && <div className="scrim" onClick={() => setOpen(false)} />}

      <main className="main">
        <Outlet />
      </main>
      <AlertBanner />
    </div>
  );
}
