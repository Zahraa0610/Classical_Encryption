import type { KeyInputProps } from "../../core/types";

// Shift picker: − / + stepper, a typed value, and a slider, all kept in 0-25.
export default function KeyInput({ value, onChange }: KeyInputProps) {
  const raw = (value as { shift?: number | string })?.shift;
  const shift = raw === undefined ? 3 : raw;
  const n = Number(shift);
  const safe = Number.isFinite(n) ? n : 0;
  const set = (v: number) => onChange({ shift: ((v % 26) + 26) % 26 });
  return (
    <div className="shift-picker">
      <div className="shift-stepper">
        <button type="button" aria-label="Decrease shift" onClick={() => set(safe - 1)}>−</button>
        <label className="shift-value">
          <span className="sr-only">Shift (0-25)</span>
          <input type="number" min={0} max={25} inputMode="numeric" value={shift}
            onChange={(e) => onChange({ shift: e.target.value === "" ? "" : Number(e.target.value) })} />
          <span aria-hidden="true">shift</span>
        </label>
        <button type="button" aria-label="Increase shift" onClick={() => set(safe + 1)}>+</button>
      </div>
      <label className="shift-slider">
        Drag to set the shift (0–25)
        <input type="range" min={0} max={25} value={Math.min(25, Math.max(0, safe))} onChange={(e) => set(Number(e.target.value))} />
      </label>
    </div>
  );
}
