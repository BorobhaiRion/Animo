/** The choices for a video, used in the message box, in Settings and in "Change look". */
import { useId, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { api, gigabytes, type State, type Tone } from "./api";

export const RATIOS = [
  { shape: "16:9", name: "Wide", use: "YouTube, slides" },
  { shape: "9:16", name: "Tall", use: "Shorts, TikTok, Reels" },
  { shape: "1:1", name: "Square", use: "Instagram post" },
  { shape: "4:5", name: "Portrait", use: "Instagram feed" },
];
/** Background, words and two accents, the same as in engine/clawkit/theme.py. */
export const STYLES = [
  { id: "night", name: "Night", colours: ["#101418", "#F4F1EA", "#58C4DD", "#FFC857"] },
  { id: "paper", name: "Paper", colours: ["#F6F8FB", "#17324D", "#1B76A0", "#C43D2D"] },
  { id: "chalkboard", name: "Chalkboard", colours: ["#1F3D34", "#F3F7EE", "#8FD3E8", "#FFE08A"] },
  { id: "blueprint", name: "Blueprint", colours: ["#123B6D", "#F2F7FF", "#7FD6FF", "#FFD75E"] },
  { id: "cartoon", name: "Cartoon", colours: ["#1B2A78", "#FFFFFF", "#74E37A", "#FFD84A"] },
];
/** How something is told. Both say what is true. */
export const TONES: { id: Tone; name: string; about: string }[] = [
  { id: "learn", name: "Educational", about: "Clear steps, names on everything and the right words" },
  { id: "fun", name: "Fun", about: "A cartoon with characters, jokes and drama. The facts stay true" },
];
/** Who should understand it. The words and the details follow. */
export const LEVELS = [
  { id: "", name: "Everyone", about: "Simple words" }, { id: "child", name: "Children", about: "Everyday words and comparisons" },
  { id: "student", name: "Pupils", about: "Exact, for school and tests" }, { id: "expert", name: "Adults who know more", about: "Details and exact terms" },
];
/** Fun looks best in bright colours, so the style goes along, unless somebody has chosen another one. */
export const withTone = (tone: Tone, style: string) => ({ tone, style: tone === "fun" && style === "night" ? "cartoon" : tone === "learn" && style === "cartoon" ? "night" : style });
export const LENGTHS = [10, 20, 30, 60];
export const QUALITIES = [{ id: "480p", name: "Low" }, { id: "720p", name: "Medium" }, { id: "1080p", name: "High" }];

export const ratioName = (shape: string) => RATIOS.find((r) => r.shape === shape)?.name ?? shape;
export const styleName = (style: string) => STYLES.find((s) => s.id === style)?.name ?? style;
export const megabytes = (bytes: number) => (bytes < 1e9 ? `${Math.round(bytes / 1e6)} MB` : gigabytes(bytes));

export function Outline({ shape }: { shape: string }) {
  const [w = 16, h = 9] = shape.split(":").map(Number);
  return <span className="outline" style={{ width: `${w / Math.max(w, h)}em`, height: `${h / Math.max(w, h)}em` }} aria-hidden="true" />;
}

/** A style as a tiny drawing: a curve and a line of text. */
export function Swatch({ style }: { style: string }) {
  const [back, ink, a, b] = (STYLES.find((s) => s.id === style) ?? STYLES[0]!).colours;
  return (
    <svg className="swatch" viewBox="0 0 48 27" aria-hidden="true"><rect width="48" height="27" fill={back} />
      <path d="M8 18C15 18 18 6 24 6S33 18 40 18" fill="none" stroke={a} strokeWidth="1.8" strokeLinecap="round" /><circle cx="24" cy="6" r="2.2" fill={b} />
      <path d="M17 22.5h14" stroke={ink} strokeWidth="1.4" strokeLinecap="round" /></svg>
  );
}

/** Two to five short choices in one row. The mark slides to the one that is chosen. */
export function Segments<T extends string | number>({ label, value, options, onChange, disabled }: {
  label: string; value: T; options: { id: T; name: ReactNode }[]; onChange: (value: T) => void; disabled?: boolean;
}) {
  const name = useId(), box = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const place = () => {
      const chosen = box.current!.querySelector<HTMLElement>("label:has(:checked)");
      box.current!.style.setProperty("--x", `${chosen?.offsetLeft ?? 0}px`);
      box.current!.style.setProperty("--w", `${chosen?.offsetWidth ?? 0}px`);
    };
    place();
    const watch = new ResizeObserver(place);
    watch.observe(box.current!);
    return () => watch.disconnect();
  }, [value]);
  return (
    <div ref={box} className="segments" role="radiogroup" aria-label={label}>
      {options.map((o) => (
        <label key={o.id}><input type="radio" name={name} checked={o.id === value} disabled={disabled} onChange={() => onChange(o.id)} /><span>{o.name}</span></label>
      ))}
    </div>
  );
}

export function Switch({ label, on, onChange }: { label: string; on: boolean; onChange: (on: boolean) => void }) {
  return <button type="button" className="switch" role="switch" aria-checked={on} aria-label={label} onClick={() => onChange(!on)}><span /></button>;
}

/** "3:2" or "3x2" becomes "3:2". The same limits as in the engine. */
function parse(text: string): string | null {
  const [w, h, ...rest] = text.split(/[:x]/).map((part) => Number(part.trim() || NaN));
  return w && h && !rest.length && w / h <= 2.4 && w / h >= 1 / 2.4 ? `${w}:${h}` : null;
}

function Tile({ group, checked, onChoose, picture, children }: { group: string; checked: boolean; onChoose: () => void; picture: ReactNode; children: ReactNode }) {
  return <label className="tile"><input type="radio" name={group} checked={checked} onChange={onChoose} />{picture}<span>{children}</span></label>;
}

/** Any ratio, typed as two numbers. */
export function OwnRatio({ value, onChange }: { value: string; onChange: (shape: string) => void }) {
  const [text, setText] = useState(value);
  const usable = parse(text) !== null;
  return (
    <label className="own">Your own
      <input value={text} aria-label="Your own ratio, width to height" aria-invalid={!usable} onChange={(e) => { setText(e.target.value); const shape = parse(e.target.value); if (shape) onChange(shape); }} />
      <small className={usable ? "" : "problem"}>{usable ? "Width to height" : "Two numbers, such as 3:2. One side can be up to 2.4 times the other."}</small>
    </label>
  );
}

export function RatioTiles({ value, onChange }: { value: string; onChange: (shape: string) => void }) {
  const group = useId(), preset = RATIOS.some((r) => r.shape === value);
  const [own, setOwn] = useState(!preset);
  return (
    <>
      <div className="tiles five" role="radiogroup" aria-label="Video ratio">
        {RATIOS.map((r) => (
          <Tile key={r.shape} group={group} checked={!own && value === r.shape} onChoose={() => { setOwn(false); onChange(r.shape); }} picture={<Outline shape={r.shape} />}>
            {r.name}<small>{r.shape}</small></Tile>
        ))}
        <Tile group={group} checked={own} onChoose={() => { setOwn(true); if (preset) onChange("3:2"); }} picture={<Outline shape={own ? value : "3:2"} />}>Other<small>{own ? value : "Any"}</small></Tile>
      </div>
      {own && <OwnRatio value={value} onChange={onChange} />}
    </>
  );
}

export function StyleTiles({ value, onChange }: { value: string; onChange: (style: string) => void }) {
  const group = useId();
  return (
    <div className="tiles five" role="radiogroup" aria-label="Style">
      {STYLES.map((s) => <Tile key={s.id} group={group} checked={value === s.id} onChoose={() => onChange(s.id)} picture={<Swatch style={s.id} />}>{s.name}</Tile>)}
    </div>
  );
}

/** The voice is a separate download, offered the first time somebody wants one. */
export function GetVoice({ state }: { state: State }) {
  const { voice, download } = state;
  const [problem, setProblem] = useState("");
  if (download?.id === "voice" && !download.error) {
    return (
      <div className="download">
        <progress max={download.size} value={download.done} aria-label="Downloading the voices" />
        <span>{megabytes(download.done)} of {megabytes(download.size)}</span>
        <button type="button" onClick={() => void api.stopDownload()}>Stop</button>
      </div>
    );
  }
  const wrong = problem || (download?.id === "voice" && download.error);
  return (
    <div className="get">
      <button type="button" onClick={() => { setProblem(""); api.downloadVoice().catch((e: Error) => setProblem(e.message)); }}>Get voices, {megabytes(voice.size)}</button>
      {wrong && <p className="problem" role="alert">{wrong}</p>}
    </div>
  );
}

export const languagesOf = (state: State) => [...new Set(state.voice.voices.map((v) => v.language))];
export const voiceName = (state: State, id: string) => state.voice.voices.find((v) => v.id === id)?.name.split(",")[0] ?? "No voice";

export function VoiceSelect({ state, value, onChange }: { state: State; value: string; onChange: (voice: string) => void }) {
  if (!state.voice.installed) return <GetVoice state={state} />;
  return (
    <select aria-label="Voice" value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">No voice, only text</option>
      {languagesOf(state).map((language) => (
        <optgroup key={language} label={language}>
          {state.voice.voices.filter((v) => v.language === language).map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
        </optgroup>
      ))}
    </select>
  );
}
