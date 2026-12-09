import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fmtTime } from "../api";
import { useLive } from "../live";
import { ackAlert } from "../ackAlert";
import { chime, vibrate } from "../chime";
import { FaceThumb } from "../components/AlertDetail";
import { Avatar, ErrorNote } from "../components/ui";
import { dropAlert, queueAlert } from "./takeoverQueue";

const VIP_SHOW_MS = 20000;

/** Blacklist: the whole screen turns into a stop sign until someone presses รับทราบ. */
function BlacklistLayer({ a, more, onDone, onOpen }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const ackRef = useRef(null);
  useEffect(() => { ackRef.current?.focus(); }, []);

  const ack = async () => {
    setBusy(true);
    setError("");
    try { await ackAlert(a.alert_id, () => onDone(a.alert_id)); } catch (e) { setError(e.message); } finally { setBusy(false); }
  };

  return (
    <div className="m-takeover" role="alertdialog" aria-modal="true" aria-labelledby="m-takeover-title" aria-describedby="m-takeover-who">
      <div className="m-takeover-body">
        <p id="m-takeover-title" className="m-takeover-title">พบบุคคลในรายชื่อ Blacklist</p>
        {more > 0 && <p className="m-takeover-more">รอรับทราบอีก {more} รายการ</p>}
        <div className="m-takeover-faces">
          <FaceThumb alert={a} size={112} />
          <Avatar name={a.person.full_name} url={a.person.photo_url} category="blacklist" size={72} />
        </div>
        <div id="m-takeover-who">
          <p className="m-takeover-name">{a.person.full_name}</p>
          <p className="m-takeover-meta">{a.camera.camera_name} {a.camera.location}</p>
          <p className="m-takeover-meta">เวลา {fmtTime(a.detected_at)} น. ตรงกัน {Math.round(a.similarity * 100)}%</p>
        </div>
        <button ref={ackRef} className="btn btn-on-color m-takeover-ack" onClick={ack} disabled={busy}>
          {busy ? "กำลังบันทึก…" : "รับทราบ"}
        </button>
        <button className="btn btn-link-light m-takeover-open" onClick={() => onOpen(a)}>ดูรายละเอียด</button>
        <ErrorNote error={error} />
      </div>
    </div>
  );
}

/** VIP: a yellow strip across the top that goes away by itself after 20 seconds. */
function VipStrip({ a, more, onClose, onOpen }) {
  return (
    <div className="m-vip" role="status">
      <button className="m-vip-main" onClick={() => onOpen(a)}>
        <Avatar name={a.person.full_name} url={a.person.photo_url} category="vip" size={38} />
        <span className="m-vip-text">
          <strong>บุคคลสำคัญ (VIP) มาถึง{more > 0 ? ` และอีก ${more} คน` : ""}</strong>
          <span>{a.person.full_name} ที่ {a.camera.camera_name} เวลา {fmtTime(a.detected_at)} น.</span>
        </span>
      </button>
      <button className="m-vip-close" onClick={() => onClose(a.alert_id)} aria-label="ซ่อนการแจ้งเตือน VIP">✕</button>
    </div>
  );
}

/** Live alerts on the phone: shakes, chimes and shows the newest one; the rest wait behind it. */
export default function Takeover() {
  const [black, setBlack] = useState([]);
  const [vip, setVip] = useState([]);
  const timers = useRef(new Set());
  const navigate = useNavigate();
  useEffect(() => () => timers.current.forEach(clearTimeout), []);

  const drop = (id) => {
    setBlack((q) => dropAlert(q, id));
    setVip((q) => dropAlert(q, id));
  };
  const open = (a) => {
    drop(a.alert_id);
    navigate(`/m/alerts/${a.alert_id}`);
  };

  useLive("alert", (a) => {
    if (a.person.category === "blacklist") {
      setBlack((q) => queueAlert(q, a));
      vibrate([300, 100, 300, 100, 600]);
    } else {
      setVip((q) => queueAlert(q, a));
      vibrate(200);
      const t = setTimeout(() => { timers.current.delete(t); drop(a.alert_id); }, VIP_SHOW_MS);
      timers.current.add(t);
    }
    chime(a.person.category);
  });
  useLive("alert_ack", (a) => drop(a.alert_id));

  return (
    <>
      {vip[0] && <VipStrip a={vip[0]} more={vip.length - 1} onClose={drop} onOpen={open} />}
      {black[0] && <BlacklistLayer key={black[0].alert_id} a={black[0]} more={black.length - 1} onDone={drop} onOpen={open} />}
    </>
  );
}
