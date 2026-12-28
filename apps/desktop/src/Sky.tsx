import { memo, useEffect } from "react";
import { calm } from "./motion";

/** A star with four points. The app shows it where it thinks. */
export const STAR = "M50 0C53.500 33 67 46.500 100 50C67 53.500 53.500 67 50 100C46.500 67 33 53.500 0 50C33 46.500 46.500 33 50 0Z";

/** The same stars every time, so the sky does not jump. */
const chance = ((seed: number) => () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; })(20261228);
const DUST = Array.from({ length: 170 }, () => ({ x: chance() * 1600, y: chance() * 1000, r: 0.4 + chance() ** 4 * 1.3, o: 0.16 + chance() * 0.5 }));
const BRIGHT = Array.from({ length: 12 }, (_, i) => ({ x: 4 + ((i * 37 + 11) % 93), y: 5 + ((i * 53 + 7) % 89), size: 9 + chance() * 10, part: (i % 3) + 1 }));

/** Stars behind the app. Nothing moves by itself. Every few seconds, one part of the app glows in a colour and fades again. In between, it takes no power from the AI. */
export const Sky = memo(function Sky() {
  useEffect(() => {
    const root = document.documentElement;
    let timer = 0, last = 0;
    const rest = () => { delete root.dataset.glow; timer = window.setTimeout(shine, 5000 + Math.random() * 7000); };
    const shine = () => {
      if (document.hidden || calm()) return rest();
      last = ((last + Math.floor(Math.random() * 2)) % 3) + 1;  // never the same one twice
      root.dataset.hue = root.dataset.glow = String(last);  // the hue stays while it fades
      timer = window.setTimeout(rest, 3800);
    };
    timer = window.setTimeout(shine, 1200);
    return () => { clearTimeout(timer); delete root.dataset.glow; };
  }, []);
  return (
    <div className="sky" aria-hidden="true">
      <svg viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">{DUST.map((s, i) => <circle key={i} cx={s.x.toFixed(1)} cy={s.y.toFixed(1)} r={s.r.toFixed(2)} opacity={s.o.toFixed(2)} />)}</svg>
      <i className="cloud" />
      {BRIGHT.map((s, i) => <svg key={i} className={`bright b${s.part}`} viewBox="0 0 100 100" style={{ left: `${s.x}%`, top: `${s.y}%`, width: s.size }}><path d={STAR} /></svg>)}
    </div>
  );
});

/** The star of the app. While it "works", it turns, breathes and changes its colour. Otherwise it turns a little with every letter that is typed. */
export const Spark = ({ works = false, letters = 0, label }: { works?: boolean; letters?: number; label?: string }) => (
  <span className={works ? "spark works" : "spark"} style={works ? undefined : { rotate: `${letters * 9}deg` }} {...(label ? { role: "status", "aria-label": label } : { "aria-hidden": true })}>
    <svg viewBox="0 0 100 100"><path d={STAR} /></svg><svg className="hue" viewBox="0 0 100 100"><path d={STAR} /></svg>
  </span>
);

/** How far a video is, from 0 to 1. Without "part", nobody knows how long it takes, and a light travels along. */
export const Trail = ({ part }: { part: number | null }) => (
  <>
    <progress className="hidden" aria-label="Progress" max={1} value={part ?? undefined} />
    <span className={part === null ? "trail open" : "trail"} aria-hidden="true"><i style={part === null ? undefined : { translate: `${(part - 1) * 100}%` }} /></span>
  </>
);
