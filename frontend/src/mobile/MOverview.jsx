import { Link, useOutletContext } from "react-router-dom";
import { fmtAgo, fmtDateLong, fmtNum, todayISO } from "../api";
import { HourlyMirror } from "../components/Charts";
import Tally from "../components/Tally";
import { Empty } from "../components/ui";

/** The executive's page: today's board, the three alert plates, the hourly chart, the cameras. */
export default function MOverview() {
  const { data, error } = useOutletContext();
  if (error && !data) return <Empty title="โหลดข้อมูลไม่สำเร็จ">{error}</Empty>;
  if (!data) return <p className="loading">กำลังโหลดข้อมูล…</p>;

  return (
    <div className="m-page">
      <header className="m-head">
        <h1>ภาพรวมวันนี้</h1>
        <p className="muted">{fmtDateLong(todayISO())}</p>
      </header>

      <section className="m-board" aria-label="สรุปจำนวนคน">
        <div className="gate-field led">
          <Tally label="เข้า" value={data.in} kind="in" />
          <div className="gate-rule" aria-hidden="true"><span className="gate-scan" /></div>
          <Tally label="อยู่ในพื้นที่" value={data.inside} kind="inside" />
          <Tally label="ออก" value={data.out} kind="out" />
        </div>
        <div className="gate-alerts">
          <Link to="/m/alerts?cat=blacklist" className="ga ga-blacklist"><span>{data.alerts.blacklist}</span>Blacklist</Link>
          <Link to="/m/alerts?cat=vip" className="ga ga-vip"><span>{data.alerts.vip}</span>VIP</Link>
          <Link to="/m/alerts" className={`ga ga-pending ${data.alerts.pending > 0 ? "ga-hot" : ""}`}><span>{data.alerts.pending}</span>รอรับทราบ</Link>
        </div>
      </section>

      <section className="panel">
        <h2>จำนวนคนรายชั่วโมง</h2>
        <HourlyMirror data={data.hourly} currentHour={new Date().getHours()} />
      </section>

      <section className="panel">
        <h2>กล้องบนเสา</h2>
        <ul className="m-cams">
          {data.cameras.map((c) => (
            <li key={c.camera_id} className={`m-cam cam-${c.status}`}>
              <div className="m-cam-id">
                <strong>{c.camera_name}</strong>
                <span className="cam-status">{c.status === "online" ? "ออนไลน์" : "ออฟไลน์"}</span>
              </div>
              <p className="m-cam-loc">{c.location}</p>
              <p className="m-cam-count">
                <span className={c.direction === "in" ? "dir-in" : "dir-out"}>{c.direction === "in" ? "เข้า" : "ออก"}</span>
                <strong>{fmtNum(c.count)}</strong> คน
                <small>{c.last_seen ? `ล่าสุด ${fmtAgo(c.last_seen)}` : "ยังไม่ส่งข้อมูล"}</small>
              </p>
            </li>
          ))}
        </ul>
        <Link to="/live" className="btn btn-block m-full-link">ดูภาพสด (เว็บเต็ม)</Link>
      </section>
    </div>
  );
}
