import { useEffect, useState } from "react";
import { useAuth } from "../App";
import { api } from "../api";
import { ErrorNote, Field } from "../components/ui";
import { demoLine, loadPublicConfig } from "../publicConfig";

export default function Login() {
  const { login } = useAuth();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [demo, setDemo] = useState("");
  useEffect(() => { loadPublicConfig().then((c) => setDemo(demoLine(c?.demo_logins))); }, []);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const r = await api("/api/auth/login", { method: "POST", body: form });
      login(r.token, r.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="login">
      <section className="login-art" aria-hidden="true">
        {/* A road warning sign: the pole, its three cameras and the virtual counting line people cross. */}
        <svg viewBox="0 0 400 400" className="login-pole">
          <polygon points="200,8 392,200 200,392 8,200" className="lp-sign" />
          <polygon points="200,34 366,200 200,366 34,200" className="lp-sign-rim" />
          <g className="lp-ink">
            <rect x="192" y="104" width="16" height="176" />
            <rect x="122" y="104" width="156" height="12" />
            {[122, 186, 250].map((x) => <rect key={x} x={x} y="116" width="28" height="18" />)}
            {[150, 250].map((x) => (
              <g key={x}>
                <circle cx={x} cy="226" r="11" />
                <rect x={x - 11} y="241" width="22" height="34" />
              </g>
            ))}
          </g>
          <line x1="96" y1="290" x2="304" y2="290" className="lp-line" />
        </svg>
        <div className="login-caption">
          <p>กล้อง 3 ตัวบนเสาอัจฉริยะ</p>
          <p>นับคนเข้า-ออก และแจ้งเตือนบุคคลเฝ้าระวังทันทีที่ตรวจพบ</p>
        </div>
      </section>

      <section className="login-form-wrap">
        <form className="login-form" onSubmit={submit}>
          <h1>เข้าสู่ระบบ</h1>
          <p className="muted">ระบบตรวจจับและจดจำใบหน้าบนเสาอัจฉริยะ</p>
          <Field label="ชื่อผู้ใช้">
            <input autoComplete="username" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} required />
          </Field>
          <Field label="รหัสผ่าน">
            <input type="password" autoComplete="current-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
          </Field>
          <ErrorNote error={error} />
          <button className="btn btn-primary btn-block" disabled={busy}>{busy ? "กำลังเข้าสู่ระบบ…" : "เข้าสู่ระบบ"}</button>
          {demo && <p className="login-demo">{demo}</p>}
        </form>
      </section>
    </div>
  );
}
