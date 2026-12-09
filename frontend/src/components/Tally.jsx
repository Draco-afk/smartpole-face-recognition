import { useEffect, useRef, useState } from "react";
import { fmtNum } from "../api";

/** One LED counter on the board; the number flashes white when it changes. */
export default function Tally({ label, value, kind, sub }) {
  const [flash, setFlash] = useState(false);
  const prev = useRef(value);
  useEffect(() => {
    if (prev.current !== value) {
      setFlash(true);
      const t = setTimeout(() => setFlash(false), 700);
      prev.current = value;
      return () => clearTimeout(t);
    }
  }, [value]);
  return (
    <div className={`tally tally-${kind}`}>
      <span className="tally-label">{label}</span>
      <span className={`tally-num led-num led-${kind} ${flash ? "tally-flash" : ""}`}>{fmtNum(value)}</span>
      {sub && <span className="tally-sub">{sub}</span>}
    </div>
  );
}
