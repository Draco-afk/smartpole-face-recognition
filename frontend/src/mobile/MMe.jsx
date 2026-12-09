import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ROLE_LABEL } from "../api";
import { useAuth } from "../App";
import { chime, unlockAudio, vibrate } from "../chime";
import { ErrorNote } from "../components/ui";
import { detectEnv, disablePush, enablePush, pushState, pushSupport, savedCategories, sendTestPush } from "../push";

const CHOICES = [["blacklist", "Blacklist เท่านั้น"], ["blacklist,vip", "Blacklist + VIP"]];

/** Push when the screen is off. What it shows depends on what this browser can do. */
function PushControls() {
  const support = useMemo(() => pushSupport(detectEnv()), []);
  const [state, setState] = useState("loading");
  const [cats, setCats] = useState(savedCategories);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  useEffect(() => { if (support === "ok") pushState().then(setState); }, [support]);

  const run = async (job) => {
    setBusy(true);
    setError("");
    setNote("");
    try { await job(); } catch (e) { setError(e.message); }
    setState(await pushState());
    setBusy(false);
  };
  const on = state === "on";
  const toggle = () => run(() => (on ? disablePush() : enablePush(cats)));
  const choose = (v) => {
    setCats(v);
    if (on) run(() => enablePush(v));
  };
  const test = () => run(async () => {
    const n = await sendTestPush();
    setNote(n ? "ส่งแล้ว ดูที่แถบแจ้งเตือนของโทรศัพท์" : "ยังไม่มีเครื่องที่เปิดการแจ้งเตือนไว้");
  });

  if (support === "iframe") {
    return <a href={window.location.href} target="_top" className="btn btn-block m-ack">เปิดเว็บแบบเต็มหน้าเพื่อเปิดการแจ้งเตือน</a>;
  }
  if (support === "ios-install") {
    return (
      <>
        <p>บน iPhone ต้องเพิ่มเว็บนี้ไว้ที่หน้าจอโฮมก่อน จึงจะได้รับการแจ้งเตือนเมื่อปิดหน้าจอ</p>
        <ol className="m-steps">
          <li>แตะปุ่มแชร์ของ Safari (สี่เหลี่ยมมีลูกศรชี้ขึ้น)</li>
          <li>เลือก "เพิ่มไปยังหน้าจอโฮม"</li>
          <li>เปิด SmartPole จากไอคอนบนหน้าจอโฮม แล้วกลับมาที่หน้านี้</li>
        </ol>
      </>
    );
  }
  if (support === "insecure") return <p>การแจ้งเตือนเมื่อปิดหน้าจอต้องเปิดเว็บผ่าน https</p>;
  if (support === "unsupported") {
    return <p>เบราว์เซอร์นี้ไม่รองรับการแจ้งเตือนเมื่อปิดหน้าจอ ใช้ Chrome บน Android หรือ Safari บน iPhone (iOS 16.4 ขึ้นไป)</p>;
  }
  if (state === "denied") {
    return (
      <p className="m-push-denied">
        เบราว์เซอร์บล็อกการแจ้งเตือนของเว็บนี้ไว้ เปิดใหม่ได้ที่การตั้งค่าเว็บไซต์: แตะไอคอนหน้าที่อยู่เว็บ เลือก "การแจ้งเตือน" เป็น "อนุญาต"
        แล้วรีเฟรชหน้านี้ (บน iPhone: การตั้งค่า &gt; การแจ้งเตือน &gt; SmartPole)
      </p>
    );
  }

  return (
    <>
      <button role="switch" aria-checked={on} className={`m-switch ${on ? "m-switch-on" : ""}`} onClick={toggle} disabled={busy || state === "loading"}>
        <span>เปิดการแจ้งเตือน</span>
        <span className="m-switch-track" aria-hidden="true"><span className="m-switch-knob" /></span>
      </button>
      <p className="muted">
        {on ? "โทรศัพท์เครื่องนี้จะได้รับการแจ้งเตือนแม้ปิดหน้าจอ จนกว่าจะออกจากระบบหรือครบเวลาเข้าสู่ระบบ" : "ปิดอยู่: จะแจ้งเตือนเฉพาะตอนเปิดหน้านี้ไว้"}
      </p>
      <fieldset className="m-radios" disabled={busy}>
        <legend>แจ้งเรื่องอะไรบ้าง</legend>
        {CHOICES.map(([v, label]) => (
          <label key={v} className={`m-radio ${cats === v ? "m-radio-on" : ""}`}>
            <input type="radio" name="push-cats" value={v} checked={cats === v} onChange={() => choose(v)} />
            {label}
          </label>
        ))}
      </fieldset>
      <button className="btn btn-block m-ack" onClick={test} disabled={busy || !on}>ทดสอบแจ้งเตือน</button>
      {note && <p className="m-push-note" role="status">{note}</p>}
      <ErrorNote error={error} />
    </>
  );
}

/** Who is signed in on this phone, Push, a sound check, and the way out. */
export default function MMe() {
  const { user, logout } = useAuth();
  const testSound = () => {
    unlockAudio();
    chime("blacklist");
    vibrate([300, 100, 300]);
  };

  return (
    <div className="m-page">
      <header className="m-head">
        <h1>{user.full_name}</h1>
        <p className="muted">{ROLE_LABEL[user.role]}</p>
        <p className="muted">ชื่อผู้ใช้ {user.username}</p>
      </header>

      <section className="panel m-me-alerts">
        <h2>การแจ้งเตือนบนมือถือ</h2>
        <PushControls />
      </section>

      <section className="panel m-me-alerts">
        <h2>เสียงและการสั่น</h2>
        <p>ขณะเปิดหน้านี้ไว้ โทรศัพท์จะส่งเสียงและสั่นเมื่อกล้องพบบุคคลใน Blacklist หรือ VIP</p>
        <button className="btn btn-block m-ack" onClick={testSound}>ทดสอบเสียงและการสั่น</button>
      </section>

      {["admin", "executive"].includes(user.role) && (
        <Link to="/persons" className="btn btn-block m-ack">เพิ่มบุคคลเฝ้าระวัง</Link>
      )}
      <Link to="/" className="btn btn-block m-ack">เปิดเว็บเต็ม</Link>
      <button className="btn btn-block btn-danger-ghost m-ack" onClick={logout}>ออกจากระบบ</button>
    </div>
  );
}
