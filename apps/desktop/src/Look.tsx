import { useState } from "react";
import { api, gigabytes, type State } from "./api";

/** Background, words and two accents, the same as in engine/clawkit/theme.py. */
const STYLES = [
  ["night", "Night", "#101418", "#F4F1EA", "#58C4DD", "#FFC857"],
  ["paper", "Paper", "#F6F8FB", "#17324D", "#1B76A0", "#C43D2D"],
  ["chalkboard", "Chalkboard", "#1F3D34", "#F3F7EE", "#8FD3E8", "#FFE08A"],
  ["blueprint", "Blueprint", "#123B6D", "#F2F7FF", "#7FD6FF", "#FFD75E"],
] as const;

/** Each style as a tiny drawing: a curve and a line of text. */
export function StylePicker({ value, onChange }: { value: string; onChange: (style: string) => void }) {
  return (
    <fieldset>
      <legend>Style</legend>
      <div className="options styles">
        {STYLES.map(([id, name, back, ink, a, b]) => (
          <button key={id} type="button" aria-pressed={value === id} onClick={() => onChange(id)}>
            <svg viewBox="0 0 48 27" aria-hidden="true"><rect width="48" height="27" rx="3" fill={back} />
              <path d="M6 19 C 14 19, 17 6, 24 6 S 34 19, 42 19" fill="none" stroke={a} strokeWidth="2" /><circle cx="24" cy="6" r="2.4" fill={b} />
              <path d="M15 23.5 H33" stroke={ink} strokeWidth="1.6" /></svg>
            {name}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

const megabytes = (bytes: number) => (bytes < 1e9 ? `${Math.round(bytes / 1e6)} MB` : gigabytes(bytes));

/** The voice is a separate download, offered the first time somebody wants one. */
export function VoicePicker({ state, value, onChange }: { state: State; value: string; onChange: (voice: string) => void }) {
  const { voice, download } = state;
  const [problem, setProblem] = useState("");
  const loading = download?.id === "voice" && !download.error ? download : null;
  const languages = [...new Set(voice.voices.map((v) => v.language))];
  if (!voice.installed) {
    return (
      <div className="voice">
        <span className="label">Voice</span>
        {loading ? (
          <div className="download">
            <progress max={loading.size} value={loading.done} aria-label="Downloading the voice" />
            <span>{megabytes(loading.done)} of {megabytes(loading.size)}</span>
            <button type="button" onClick={() => void api.stopDownload()}>Stop</button>
          </div>
        ) : (
          <div className="line">
            <button type="button" onClick={() => { setProblem(""); api.downloadVoice().catch((e: Error) => setProblem(e.message)); }}>Get a voice, {megabytes(voice.size)}</button>
            <span className="hint">Reads your videos aloud, without internet.</span>
          </div>
        )}
        {(problem || (download?.id === "voice" && download.error)) && <p className="problem" role="alert">{problem || download?.error}</p>}
      </div>
    );
  }
  return (
    <div className="voice">
      <label htmlFor="voice">Voice</label>
      <select id="voice" value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">No voice, only text</option>
        {languages.map((language) => (
          <optgroup key={language} label={language}>
            {voice.voices.filter((v) => v.language === language).map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
          </optgroup>
        ))}
      </select>
    </div>
  );
}
