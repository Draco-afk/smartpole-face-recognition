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
        {/* What the pole's camera sees: people crossing the counting line, one face boxed by the detector. No real faces. */}
        <svg viewBox="0 0 400 300" className="login-pole">
          <rect x="1" y="1" width="398" height="298" rx="4" className="lp-screen" />
          <g className="lp-people">
            <circle cx="268" cy="118" r="15" />
            <path d="M246 196v-34q0-22 22-22t22 22v34z" />
            <circle cx="150" cy="128" r="24" />
            <path d="M114 262v-58q0-38 36-38t36 38v58z" />
          </g>
          <path d="M114 88V76h12M174 76h12v12M186 168v12h-12M126 180h-12v-12" className="lp-box" />
          <rect x="114" y="56" width="74" height="17" className="lp-tag" />
          <text x="119" y="69" className="lp-tag-text">FACE 0.97</text>
          <path d="M248 104v-8h8M280 96h8v8M288 134v8h-8M256 142h-8v-8" className="lp-box-far" />
          <line x1="24" y1="226" x2="376" y2="226" className="lp-line" />
          <path d="M346 214l8-12 8 12z" className="lp-arrow" />
          <text x="18" y="26" className="lp-osd"><tspan className="lp-rec">●</tspan> REC  CAM 01</text>
          <text x="382" y="26" className="lp-osd" textAnchor="end">14:03:22</text>
          <text x="18" y="284" className="lp-osd lp-osd-dim">AI · FACE DETECT · 2 CAM</text>
        </svg>
        <div className="login-caption">
          <p>กล้อง 2 ตัวบนเสาอัจฉริยะ (ขาเข้า 1 ขาออก 1)</p>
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
