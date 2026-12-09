import { Link } from "react-router-dom";
import { ROLE_LABEL } from "../api";
import { useAuth } from "../App";
import { chime, unlockAudio, vibrate } from "../chime";

/** Who is signed in on this phone, a sound check, and the way out. */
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
        <p>ขณะเปิดหน้านี้ไว้ โทรศัพท์จะส่งเสียงและสั่นเมื่อกล้องพบบุคคลใน Blacklist หรือ VIP</p>
        <button className="btn btn-block m-ack" onClick={testSound}>ทดสอบเสียงและการสั่น</button>
      </section>

      <Link to="/" className="btn btn-block m-ack">เปิดเว็บเต็ม</Link>
      <button className="btn btn-block btn-danger-ghost m-ack" onClick={logout}>ออกจากระบบ</button>
    </div>
  );
}
