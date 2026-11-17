import type { KeyInputProps } from "../../core/types";

const VALID_A = [1, 3, 5, 7, 9, 11, 15, 17, 19, 21, 23, 25];

export default function KeyInput({ value, onChange }: KeyInputProps) {
  const key = (value as { a?: number; b?: number }) ?? {};
  const a = key.a ?? 5;
  const b = key.b ?? 8;

  return (
    <div>
      <div className="row">
        <label className="row">
          a (multiplier)
          <input type="number" min={1} max={25} style={{ width: 80 }} value={a}
            onChange={(e) => onChange({ a: Number(e.target.value), b })} />
        </label>
        <label className="row">
          b (shift, 0-25)
          <input type="number" min={0} max={25} style={{ width: 80 }} value={b}
            onChange={(e) => onChange({ a, b: Number(e.target.value) })} />
        </label>
        <span className="mono">C = ({a} &times; P + {b}) mod 26</span>
      </div>
      <p className="muted" style={{ margin: "6px 0 0" }}>
        a must have no common factor with 26. Valid values:{" "}
        {VALID_A.map((v) => (
          <button key={v} className={v === a ? "primary" : ""}
            style={{ padding: "1px 7px", margin: "2px" }}
            onClick={() => onChange({ a: v, b })}>{v}</button>
        ))}
      </p>
    </div>
  );
}
