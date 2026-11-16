import type { KeyInputProps } from "../../core/types";

export default function KeyInput({ value, onChange }: KeyInputProps) {
  const shift = (value as { shift?: number })?.shift ?? 3;
  return (
    <label className="row">
      Shift (0-25)
      <input type="number" min={0} max={25} value={shift}
        onChange={(e) => onChange({ shift: Number(e.target.value) })} />
    </label>
  );
}
