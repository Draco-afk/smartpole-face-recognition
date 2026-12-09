import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, fmtDate, fmtTime, todayISO } from "../api";
import { useLive } from "../live";
import { ackAlert } from "../ackAlert";
import { FaceThumb } from "../components/AlertDetail";
import { Avatar, Empty, ErrorNote, Tag } from "../components/ui";
import { LIST_MAX, addAlert, pendingFirst, replaceAlert } from "./alertList";

const CHIPS = [["", "ทั้งหมด"], ["blacklist", "Blacklist"], ["vip", "VIP"]];

/** "18:54 น." today, "8 ธ.ค. 69 18:54 น." for older alerts. */
const whenShort = (iso) => `${String(iso).slice(0, 10) === todayISO() ? "" : `${fmtDate(iso)} `}${fmtTime(iso)} น.`;

function AlertCard({ a, onAck }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const ack = async () => {
    setBusy(true);
    setError("");
    try { await ackAlert(a.alert_id, onAck); } catch (e) { setError(e.message); } finally { setBusy(false); }
  };
  const cat = a.person.category;
  return (
    <article className={`m-alert m-alert-${cat} ${a.is_acknowledged ? "m-alert-done" : ""}`}>
      <Link to={`/m/alerts/${a.alert_id}`} className="m-alert-main">
        <span className="m-alert-faces">
          <FaceThumb alert={a} size={52} />
          <Avatar name={a.person.full_name} url={a.person.photo_url} category={cat} size={40} />
        </span>
        <span className="m-alert-text">
          <span className="m-alert-name"><span>{a.person.full_name}</span><Tag category={cat} /></span>
          <span className="m-alert-meta">{a.camera.camera_name} · {whenShort(a.detected_at)} · ตรงกัน {Math.round(a.similarity * 100)}%</span>
        </span>
      </Link>
      {a.is_acknowledged
        ? <p className="m-alert-status done-mark">รับทราบแล้ว</p>
        : <button className={`btn btn-block m-ack ${cat === "blacklist" ? "btn-danger" : "btn-primary"}`} onClick={ack} disabled={busy}>
            {busy ? "กำลังบันทึก…" : "รับทราบ"}
          </button>}
      <ErrorNote error={error} />
    </article>
  );
}

/** The guard's page: every alert, the ones still waiting on top, one tap to acknowledge. */
export default function MAlerts() {
  const [params, setParams] = useSearchParams();
  const cat = params.get("cat") || "";
  const [list, setList] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setList(null);
    api(`/api/alerts?limit=${LIST_MAX}${cat ? `&category=${cat}` : ""}`)
      .then((r) => { setList(pendingFirst(r.items)); setError(""); })
      .catch((e) => setError(e.message));
  }, [cat]);
  useLive("alert", (a) => setList((l) => l && addAlert(l, a, cat)));
  useLive("alert_ack", (a) => setList((l) => l && replaceAlert(l, a)));
  const onAck = (a) => setList((l) => l && replaceAlert(l, a));

  return (
    <div className="m-page">
      <header className="m-head">
        <h1>การแจ้งเตือน</h1>
        <p className="muted">รายการที่ยังไม่รับทราบอยู่บนสุด</p>
      </header>
      <div className="m-chips" role="group" aria-label="กรองตามประเภท">
        {CHIPS.map(([v, label]) => (
          <button key={v || "all"} className={`m-chip ${cat === v ? "m-chip-on" : ""}`} aria-pressed={cat === v}
            onClick={() => setParams(v ? { cat: v } : {}, { replace: true })}>{label}</button>
        ))}
      </div>
      {error && !list ? <Empty title="โหลดการแจ้งเตือนไม่สำเร็จ">{error}</Empty>
        : !list ? <p className="loading">กำลังโหลด…</p>
        : list.length === 0 ? <Empty title="ยังไม่มีการแจ้งเตือน" />
        : <div className="m-alert-list">{list.map((a) => <AlertCard key={a.alert_id} a={a} onAck={onAck} />)}</div>}
    </div>
  );
}
