import type { CSSProperties } from "react";

/** A closed, flowing line through points around the middle. Every shape has the same number of points, so one can melt into another. */
function blob(reach: number[]): string {
  const at = reach.map((r, i) => { const a = (i / reach.length) * 2 * Math.PI; return [r * Math.cos(a), r * Math.sin(a)] as const; });
  const p = (i: number) => at[(i + at.length) % at.length]!;
  const say = (x: number, y: number) => `${x.toFixed(1)} ${y.toFixed(1)}`;
  return `M${say(...p(0))}` + at.map((_, i) => {
    const [a, b, c, d] = [p(i - 1), p(i), p(i + 1), p(i + 2)];
    return `C${say(b[0] + (c[0] - a[0]) / 4.6, b[1] + (c[1] - a[1]) / 4.6)} ${say(c[0] - (d[0] - b[0]) / 4.6, c[1] - (d[1] - b[1]) / 4.6)} ${say(...c)}`;
  }).join("") + "Z";
}

/** Colours of each shape, and its form on the start page and beside a conversation. */
const SHAPES = [
  { id: "sunrise", from: "#ffc21f", to: "#ff4d3d", open: [90, 78, 86, 72, 84, 94, 74], calm: [76, 88, 72, 90, 80, 72, 92] },
  { id: "lagoon", from: "#12e0c0", to: "#1667ff", open: [82, 94, 72, 88, 78, 70, 92], calm: [92, 74, 84, 70, 92, 86, 72] },
  { id: "berry", from: "#ff5fa2", to: "#6a35ff", open: [74, 86, 92, 70, 88, 78, 84], calm: [86, 72, 80, 92, 74, 90, 76] },
].map((s) => ({ ...s, open: blob(s.open), calm: blob(s.calm) }));

/** Fluid shapes behind the frosted glass. They only move when people go to another page, so they never take power from the AI. */
export const Shapes = ({ calm }: { calm: boolean }) => (
  <div className={calm ? "shapes calm" : "shapes"} aria-hidden="true">
    {SHAPES.map((s) => (
      <svg key={s.id} className={s.id} viewBox="-100 -100 200 200">
        <defs><linearGradient id={s.id} x1="0" y1="0" x2="1" y2="1"><stop offset="0.1" stopColor={s.from} /><stop offset="0.9" stopColor={s.to} /></linearGradient></defs>
        <path d={s.open} fill={`url(#${s.id})`} style={{ d: `path("${calm ? s.calm : s.open}")` } as CSSProperties} />
      </svg>
    ))}
  </div>
);
