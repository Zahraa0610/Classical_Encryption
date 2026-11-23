import type { KeyInputProps } from "../../core/types";

const VALID_A = [1, 3, 5, 7, 9, 11, 15, 17, 19, 21, 23, 25];

type Field = number | string;

/** Keep a whole number as a number; anything else (empty, 2.5, ...) is sent as typed,
 *  so the backend can say exactly what is wrong instead of us guessing 0. */
const toField = (raw: string): Field => {
  const t = raw.trim();
  return t !== "" && Number.isInteger(Number(t)) ? Number(t) : raw;
};

/** Short live hint under the inputs; the backend gives the full explanation on Encrypt. */
function hint(a: Field, b: Field): string | null {
  const whole = (v: Field) => typeof v === "number" && Number.isInteger(v);
  if (a === "" || b === "") return `Enter both a and b.`;
  if (!whole(a) || !whole(b)) return "a and b must be whole numbers.";
  const [na, nb] = [a as number, b as number];
  if (na < 0 || na > 25) return `a must be between 0 and 25 (${na} acts like ${((na % 26) + 26) % 26}).`;
  if (nb < 0 || nb > 25) return `b must be between 0 and 25 (${nb} acts like ${((nb % 26) + 26) % 26}).`;
  if (!VALID_A.includes(na)) return `a = ${na} shares a factor with 26, so it cannot be decrypted. Pick one of the values below.`;
  return null;
}

export default function KeyInput({ value, onChange }: KeyInputProps) {
  const key = (value as { a?: Field; b?: Field }) ?? {};
  const a = key.a ?? 5;
  const b = key.b ?? 8;
  const problem = hint(a, b);

  return (
    <div>
      <div className="row">
        <label className="row">
          a (multiplier)
          <input type="number" min={1} max={25} step={1} style={{ width: 80 }} value={a}
            onChange={(e) => onChange({ a: toField(e.target.value), b })} />
        </label>
        <label className="row">
          b (shift, 0-25)
          <input type="number" min={0} max={25} step={1} style={{ width: 80 }} value={b}
            onChange={(e) => onChange({ a, b: toField(e.target.value) })} />
        </label>
        <span className="mono">C = ({a === "" ? "a" : a} &times; P + {b === "" ? "b" : b}) mod 26</span>
      </div>
      <p className="muted" style={{ margin: "6px 0 0" }}>
        Rule: a and b are whole numbers from 0 to 25 (bigger or negative numbers only repeat the
        same keys, e.g. 27 acts like 1). a must also have no common factor with 26. Valid values:{" "}
        {VALID_A.map((v) => (
          <button type="button" key={v} className={v === a ? "primary" : ""}
            style={{ padding: "1px 7px", margin: "2px" }}
            onClick={() => onChange({ a: v, b })}>{v}</button>
        ))}
      </p>
      {problem && <p className="error" style={{ margin: "6px 0 0" }}>{problem}</p>}
    </div>
  );
}
