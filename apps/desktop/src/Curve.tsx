import { useEffect, useRef } from "react";
import { calm } from "./motion";

const TALL = 112, R = 40, START = 2 * R + 34, STRETCH = 46;  // in pixels. STRETCH: how far the curve moves for one radian

/** A point on a turning circle draws a wave, the picture that everybody knows from Manim. It draws itself once, turns a little with every
 * letter that is typed, and rests otherwise, so it costs nothing while the PC is busy. */
export function Curve({ letters }: { letters: number }) {
  const svg = useRef<SVGSVGElement>(null);
  const turn = useRef({ now: 0, goal: 0, frame: 0, wide: 0, last: letters });

  const draw = useRef(() => {
    const root = svg.current, t = turn.current;
    if (!root) return;
    const [wave, arm, link, dot] = ["wave-line", "arm", "link", "dot"].map((name) => root.querySelector(`.${name}`)!);
    const mid = TALL / 2, x = 4 + R + R * Math.cos(t.now), y = mid - R * Math.sin(t.now);
    const end = Math.min(t.wide, START + t.now * STRETCH);
    let d = `M${START} ${y.toFixed(1)}`;
    for (let at = START + 5; at < end; at += 5) d += `L${at} ${(mid - R * Math.sin(t.now - (at - START) / STRETCH)).toFixed(1)}`;
    wave!.setAttribute("d", d);
    arm!.setAttribute("d", `M${4 + R} ${mid}L${x.toFixed(1)} ${y.toFixed(1)}`);
    link!.setAttribute("d", `M${x.toFixed(1)} ${y.toFixed(1)}H${START}`);
    dot!.setAttribute("transform", `translate(${x.toFixed(1)} ${y.toFixed(1)})`);
  }).current;

  const go = useRef(() => {
    const t = turn.current;
    if (t.frame) return;
    if (calm()) { t.now = t.goal; draw(); return; }
    const step = () => {
      t.now += (t.goal - t.now) * 0.075;
      if (t.goal - t.now < 0.004) { t.now = t.goal; t.frame = 0; } else t.frame = requestAnimationFrame(step);
      draw();
    };
    t.frame = requestAnimationFrame(step);
  }).current;

  useEffect(() => {
    const t = turn.current;
    const watch = new ResizeObserver(([entry]) => {
      t.wide = entry!.contentRect.width;
      t.goal = Math.max(t.goal, (t.wide - START) / STRETCH + 0.9);  // long enough to reach the other side, and never flat at the end
      draw(); go();
    });
    watch.observe(svg.current!);
    return () => { watch.disconnect(); cancelAnimationFrame(t.frame); t.frame = 0; };
  }, []);

  useEffect(() => {
    const t = turn.current, change = Math.abs(letters - t.last);
    t.last = letters;
    if (change) { t.goal += Math.min(3, 0.3 * change); go(); }
  }, [letters]);

  return (
    <svg ref={svg} className="curve" height={TALL} aria-hidden="true">
      <circle className="ring" cx={4 + R} cy={TALL / 2} r={R} /><path className="link" /><path className="arm" /><path className="wave-line" /><circle className="dot" r="5" />
    </svg>
  );
}

const WIDE = 720, HIGH = 34;
const WAVE = Array.from({ length: 241 }, (_, i) => `${i ? "L" : "M"}${6 + (i * (WIDE - 12)) / 240} ${(HIGH / 2 - 11 * Math.sin((i / 240) * Math.PI * 18)).toFixed(2)}`).join("");

/** The same curve as a progress bar. "part" goes from 0 to 1. Without it, nobody knows how long it takes, and a point travels along. */
export function ProgressCurve({ part }: { part: number | null }) {
  return (
    <>
      <progress className="hidden" aria-label="Progress" max={1} value={part ?? undefined} />
      <svg className={part === null ? "track open" : "track"} viewBox={`0 0 ${WIDE} ${HIGH}`} aria-hidden="true">
        <path className="rest" d={WAVE} />
        <path className="done" d={WAVE} pathLength={1} style={{ strokeDasharray: `${part ?? 0} 2` }} />
        <path className="head" d={WAVE} pathLength={1} style={part === null ? undefined : { strokeDashoffset: -part }} />
      </svg>
    </>
  );
}
