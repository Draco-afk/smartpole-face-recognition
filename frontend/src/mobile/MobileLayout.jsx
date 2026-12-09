import { useEffect } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { fmtNum, todayISO } from "../api";
import { connectLive } from "../live";
import { useDashboard } from "../dashboardState";
import { usePendingCount } from "../usePendingCount";
import { ICON } from "../components/icons";
import { unlockAudio } from "../chime";
import Takeover from "./Takeover";
import { refreshPush } from "../push";

const TABS = [
  { to: "/m/alerts", label: "แจ้งเตือน", icon: "alert", badge: true },
  { to: "/m/overview", label: "ภาพรวม", icon: "dash" },
  { to: "/m/me", label: "ฉัน", icon: "me" },
];

function StripCell({ kind, label, value }) {
  return (
    <div className={`m-strip-cell tally-${kind}`}>
      <span className="tally-label">{label}</span>
      <span className={`m-strip-num led-num led-${kind}`}>{value == null ? "–" : fmtNum(value)}</span>
    </div>
  );
}

/** The phone shell: today's counts on a small LED strip, the page, and three thumb-sized tabs. */
export default function MobileLayout() {
  const dash = useDashboard(todayISO());
  const pending = usePendingCount();
  const { pathname } = useLocation();
  useEffect(() => { connectLive(); refreshPush(); }, []);
  // phones keep sound muted until a touch; every tap resumes it (iOS suspends it again in the background)
  useEffect(() => {
    window.addEventListener("pointerdown", unlockAudio);
    return () => window.removeEventListener("pointerdown", unlockAudio);
  }, []);

  // the overview opens with the big board, which already says the same three numbers
  const showStrip = pathname !== "/m/overview";
  const d = dash.data;

  return (
    <div className="m-shell">
      <Takeover />
      {showStrip && (
        <header className="m-strip led" aria-label="จำนวนคนวันนี้">
          <StripCell kind="in" label="เข้า" value={d?.in} />
          <StripCell kind="inside" label="อยู่ในพื้นที่" value={d?.inside} />
          <StripCell kind="out" label="ออก" value={d?.out} />
        </header>
      )}
      <main className="m-main">
        <Outlet context={dash} />
      </main>
      <nav className="m-tabs" aria-label="เมนูหลัก">
        {TABS.map((t) => (
          <NavLink key={t.to} to={t.to} className="m-tab">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d={ICON[t.icon]} /></svg>
            <span>{t.label}</span>
            {t.badge && pending > 0 && <span className="m-badge" aria-label={`รอรับทราบ ${pending} รายการ`}>{pending}</span>}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
