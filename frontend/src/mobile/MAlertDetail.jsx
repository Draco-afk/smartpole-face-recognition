import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, fmtDateTime } from "../api";
import { useLive } from "../live";
import { ackAlert } from "../ackAlert";
import { FaceThumb } from "../components/AlertDetail";
import { Avatar, Empty, ErrorNote, Tag } from "../components/ui";

const Back = () => <Link to="/m/alerts" className="m-back">‹ กลับไปรายการแจ้งเตือน</Link>;

/** One alert in full: the frame, the face against the watch-list photo, and the acknowledge button. */
export default function MAlertDetail() {
  const id = Number(useParams().id);
  const [a, setA] = useState(undefined); // undefined while loading, null when not found
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [ackError, setAckError] = useState("");

  useEffect(() => {
    setA(undefined);
    api("/api/alerts?limit=200")
      .then((r) => setA(r.items.find((x) => x.alert_id === id) ?? null))
      .catch((e) => setError(e.message));
  }, [id]);
  useLive("alert_ack", (x) => { if (x.alert_id === id) setA(x); });

  const ack = async () => {
    setBusy(true);
    setAckError("");
    try { await ackAlert(id, setA); } catch (e) { setAckError(e.message); } finally { setBusy(false); }
  };

  if (error) return <div className="m-page"><Back /><Empty title="โหลดการแจ้งเตือนไม่สำเร็จ">{error}</Empty></div>;
  if (a === undefined) return <p className="loading">กำลังโหลด…</p>;
  if (a === null) return <div className="m-page"><Back /><Empty title="ไม่พบการแจ้งเตือนนี้" /></div>;

  const cat = a.person.category;
  const isBlack = cat === "blacklist";
  return (
    <div className="m-page m-detail">
      <Back />
      <header className={`m-detail-head m-detail-${cat}`}>
        <p>{isBlack ? "พบบุคคลในรายชื่อ Blacklist" : "บุคคลสำคัญ (VIP) มาถึง"}</p>
        <h1>{a.person.full_name}</h1>
      </header>

      {a.is_acknowledged
        ? <p className="m-detail-status done-mark">รับทราบแล้ว</p>
        : <button className={`btn btn-block m-ack ${isBlack ? "btn-danger" : "btn-primary"}`} onClick={ack} disabled={busy}>
            {busy ? "กำลังบันทึก…" : "รับทราบ"}
          </button>}
      <ErrorNote error={ackError} />

      <figure className="detail-frame">
        {a.frame_url
          ? <img src={a.frame_url} alt={`ภาพเต็มจาก ${a.camera.camera_name} ขณะตรวจพบ`} />
          : <div className="detail-noframe">ระบบ AI ไม่ได้ส่งภาพเต็มของเหตุการณ์นี้มา</div>}
        <figcaption>ภาพจาก {a.camera.camera_name} ({a.camera.location})</figcaption>
      </figure>

      <div className="compare">
        <figure>
          <FaceThumb alert={a} size={84} />
          <figcaption>ใบหน้าที่กล้องจับได้</figcaption>
        </figure>
        <div className={`compare-sim compare-${cat}`}>
          <strong>{Math.round(a.similarity * 100)}%</strong>
          <span>ความคล้าย</span>
        </div>
        <figure>
          <Avatar name={a.person.full_name} url={a.person.photo_url} category={cat} size={84} />
          <figcaption>รูปที่ลงทะเบียนไว้</figcaption>
        </figure>
      </div>

      <dl className="facts">
        <dt>ชื่อ</dt><dd>{a.person.full_name} <Tag category={cat} /></dd>
        {a.person.note && <><dt>หมายเหตุ</dt><dd>{a.person.note}</dd></>}
        <dt>กล้อง</dt><dd>{a.camera.camera_name} ({a.camera.direction === "in" ? "ขาเข้า" : "ขาออก"})</dd>
        <dt>ตำแหน่ง</dt><dd>{a.camera.location}</dd>
        <dt>เวลา</dt><dd>{fmtDateTime(a.detected_at)}</dd>
      </dl>
    </div>
  );
}
