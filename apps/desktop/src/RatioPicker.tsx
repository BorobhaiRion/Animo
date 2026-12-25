import { useId, useState } from "react";

const PRESETS = [
  { shape: "16:9", name: "Wide", use: "YouTube, slides" },
  { shape: "9:16", name: "Tall", use: "Shorts, TikTok, Reels" },
  { shape: "1:1", name: "Square", use: "Instagram post" },
  { shape: "4:5", name: "Portrait", use: "Instagram feed" },
];

export function Outline({ shape }: { shape: string }) {
  const [w = 16, h = 9] = shape.split(":").map(Number);
  const scale = 22 / Math.max(w, h);
  return <span className="outline" style={{ width: w * scale, height: h * scale }} aria-hidden="true" />;
}

/** "3:2" or "3x2" becomes "3:2". The same limits as in the engine. */
function parse(text: string): string | null {
  const [w, h, ...rest] = text.split(/[:x]/).map((part) => Number(part.trim() || NaN));
  return w && h && !rest.length && w / h <= 2.4 && w / h >= 1 / 2.4 ? `${w}:${h}` : null;
}

/** Choose a video ratio: four common ones, or any other. */
export function RatioPicker({ value, onChange }: { value: string; onChange: (shape: string) => void }) {
  const isPreset = PRESETS.some((p) => p.shape === value);
  const [own, setOwn] = useState(!isPreset);
  const [text, setText] = useState(isPreset ? "3:2" : value);
  const field = useId();
  const usable = parse(text) !== null;

  const typed = (next: string) => {
    setText(next);
    const shape = parse(next);
    if (shape) onChange(shape);
  };

  return (
    <fieldset className="ratios">
      <legend>Video ratio</legend>
      <div className="options">
        {PRESETS.map((p) => (
          <button key={p.shape} type="button" aria-pressed={!own && value === p.shape} title={p.use}
            onClick={() => { setOwn(false); onChange(p.shape); }}>
            <Outline shape={p.shape} />
            <span>{p.name} <small>{p.shape}</small></span>
          </button>
        ))}
        <button type="button" aria-pressed={own} onClick={() => { setOwn(true); typed(text); }}>
          <span>Other</span>
        </button>
        {own && (
          <label className="own" htmlFor={field}>
            <span className="hidden">Your ratio, width to height</span>
            <input id={field} value={text} size={6} onChange={(e) => typed(e.target.value)} placeholder="3:2"
              aria-invalid={!usable} aria-describedby={usable ? undefined : `${field}-help`} />
          </label>
        )}
      </div>
      {own && !usable && <p id={`${field}-help`} className="problem">Type two numbers, such as 3:2. One side can be up to 2.4 times the other.</p>}
    </fieldset>
  );
}
