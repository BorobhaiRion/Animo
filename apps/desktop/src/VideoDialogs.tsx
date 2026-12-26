import { useState } from "react";
import { api, type Project, type State, type Version } from "./api";
import { PRIVATE } from "./Composer";
import { Dialog } from "./Dialog";
import type { Run } from "./Models";
import { QUALITIES, RatioTiles, Segments, StyleTiles, VoiceSelect } from "./Options";

type Props = { project: Project; version: Version; run: Run; onClose: () => void };

export function WordsDialog({ project, version, run, onClose }: Props) {
  const [texts, setTexts] = useState(() => version.texts.map((t) => t.text));
  const changes = Object.fromEntries(version.texts.flatMap((t, i) => (texts[i] !== t.text ? [[t.id, texts[i] ?? t.text]] : [])));
  return (
    <Dialog title="Edit words" onClose={onClose}>
      <p>This doesn't use the AI, so the new version is ready in under a minute.</p>
      <form onSubmit={async (e) => {
        e.preventDefault();
        if (await run(() => api.add(project.id, { kind: "words", base: version.id, changes }))) onClose();
      }}>
        <div className="words-list">
          {version.texts.map((t, i) => (
            <label key={t.id}><span>{t.kind}</span>
              <input {...PRIVATE} value={texts[i]} maxLength={300} onChange={(e) => setTexts(texts.map((old, j) => (j === i ? e.target.value : old)))} />
            </label>
          ))}
        </div>
        <footer><button type="button" onClick={onClose}>Cancel</button><button type="submit" className="main" disabled={!Object.keys(changes).length}>Update video</button></footer>
      </form>
    </Dialog>
  );
}

/** Ratio, style and voice together, so three wishes need one new version and not three. */
export function LookDialog({ project, version, state, run, onClose }: Props & { state: State }) {
  const before = { shape: version.shape, style: version.style ?? "night", voice: version.voice ?? "" };
  const [look, setLook] = useState(before);
  const changed = (["shape", "style", "voice"] as const).filter((k) => look[k] !== before[k]);
  const make = async () => {
    const wanted = Object.fromEntries(changed.map((k) => [k, look[k]]));
    if (await run(() => api.add(project.id, { kind: "look", base: version.id, ...wanted }))) onClose();
  };
  return (
    <Dialog title="Change look" className="wide" onClose={onClose}>
      <p>The content stays the same and is laid out again for the new shape. This doesn't use the AI.</p>
      <h3>Ratio</h3>
      <RatioTiles value={look.shape} onChange={(shape) => setLook({ ...look, shape })} />
      <h3>Style</h3>
      <StyleTiles value={look.style} onChange={(style) => setLook({ ...look, style })} />
      <div className="row"><div><h3>Voice</h3><p>Choose the language your video is written in.</p></div>
        <div className="control"><VoiceSelect state={state} value={look.voice} onChange={(voice) => setLook({ ...look, voice })} /></div></div>
      <footer><button type="button" onClick={onClose}>Cancel</button><button type="button" className="main" disabled={!changed.length} onClick={() => void make()}>Make this version</button></footer>
    </Dialog>
  );
}

const ALL_QUALITIES = [...QUALITIES, { id: "1440p", name: "Very high" }, { id: "4k", name: "4K" }];

export function SaveDialog({ project, version, run, onClose }: Props) {
  const [quality, setQuality] = useState(version.quality === "1080p" ? "1440p" : "1080p");
  const [fps, setFps] = useState(30);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState<string | null>(null);
  const save = async () => {
    setSaving(true);
    await run(async () => setSaved((await api.save(project.id, version.id, quality, fps)).name));
    setSaving(false);
  };
  if (saved) {
    return (
      <Dialog title="Video saved" onClose={onClose}>
        <p role="status"><strong>{saved}</strong> is in the output folder of this project.</p>
        <footer><button type="button" onClick={onClose}>Close</button><button type="button" className="main" onClick={() => run(() => api.showOutput(project.id))}>Show in folder</button></footer>
      </Dialog>
    );
  }
  return (
    <Dialog title="Save in another quality" onClose={onClose}>
      <p>The {version.quality} video is already in the output folder. This adds a second file.</p>
      <div className="row"><h3>Quality</h3><Segments label="Quality" value={quality} disabled={saving} onChange={setQuality} options={ALL_QUALITIES} /></div>
      <div className="row"><h3>Motion</h3><Segments label="Motion" value={fps} disabled={saving} onChange={setFps} options={[{ id: 30, name: "Standard" }, { id: 60, name: "Extra smooth" }]} /></div>
      {saving && <p role="status">Drawing it in {quality}. Longer videos and 4K can take several minutes.</p>}
      <footer>
        <button type="button" onClick={() => (saving ? void api.stop() : onClose())}>{saving ? "Stop" : "Cancel"}</button>
        <button type="button" className="main" disabled={saving} onClick={() => void save()}>{saving ? "Saving…" : "Save"}</button>
      </footer>
    </Dialog>
  );
}
