import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../App";
import { ROLE_LABEL } from "../api";
import { connectLive, useLiveStatus } from "../live";
import AlertBanner from "./AlertBanner";
import { ICON } from "./icons";
import { usePendingCount } from "../usePendingCount";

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

/** The mark: a camera lens inside the four corners a face detector draws. Same drawing as the favicon and app icon. */
export function BrandMark({ size = 30 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 30 30" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.4">
      <path d="M2 9V2h7M21 2h7v7M28 21v7h-7M9 28H2v-7" strokeLinecap="square" />
      <circle cx="15" cy="15" r="7.2" />
      <circle cx="15" cy="15" r="2.8" fill="currentColor" stroke="none" />
    </svg>
  );
}

const LIVE_TEXT = { online: "เชื่อมต่อแบบเรียลไทม์", connecting: "กำลังเชื่อมต่อ…", offline: "ขาดการเชื่อมต่อ" };

export default function Layout() {
  const { user, logout } = useAuth();
  const live = useLiveStatus();
  const pending = usePendingCount();
  const [open, setOpen] = useState(false);
  const loc = useLocation();

  useEffect(() => { connectLive(); }, []);
  useEffect(() => setOpen(false), [loc.pathname]);

  return (
    <div className="shell">
      <aside className={`side ${open ? "side-open" : ""}`}>
        <div className="brand">
          <div className="brand-plate">
            <BrandMark />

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
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d={ICON.phone} /></svg>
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
        <span className="brand-plate"><BrandMark size={22} /><strong>Smart Pole</strong></span>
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
