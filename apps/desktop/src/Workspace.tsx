import { useEffect, useRef, useState } from "react";
import { api, clock, pictureUrl, videoUrl, type Job, type Project, type State, type Version } from "./api";
import { Dialog } from "./Dialog";
import { StylePicker, VoicePicker } from "./Look";
import { Pictures } from "./Pictures";
import { RatioPicker } from "./RatioPicker";

type Run = (action: () => Promise<unknown>) => Promise<boolean>;

/** The model's real plan. Cards appear when the model has written them. */
function Storyboard({ plan, working }: { plan: string[]; working: boolean }) {
  if (!plan.length) return null;
  return (
    <ol className={working ? "storyboard working" : "storyboard"} aria-label="Storyboard">
      {plan.map((line, i) => <li key={i}>{line}</li>)}
    </ol>
  );
}

const about = (seconds: number) => (seconds < 90 ? "about a minute" : `about ${Math.round(seconds / 60)} minutes`);

function Working({ job, shape, usual }: { job: Job; shape: string; usual: number | null }) {
  const [w = 16, h = 9] = shape.split(":").map(Number);
  return (
    <div className={w > h ? "screen waiting" : "screen waiting tall"} style={{ aspectRatio: `${w} / ${h}` }}>
      <svg viewBox="0 0 200 60" aria-hidden="true"><path d="M5 30 C 20 0, 35 0, 50 30 S 80 60, 100 30 S 135 0, 150 30 S 180 60, 195 30" pathLength={1} /></svg>
      <p role="status">{job.stage}</p>
      <p className="time">{clock(job.elapsed)}</p>
      {usual && job.stage !== "Planning the video" && <p className="time">Usually takes {about(usual)} on this PC</p>}
      <button type="button" onClick={() => void api.stop()}>Stop</button>
    </div>
  );
}

function WordsDialog({ project, version, run, onClose }: { project: Project; version: Version; run: Run; onClose: () => void }) {
  const [texts, setTexts] = useState(() => version.texts.map((t) => t.text));
  const changes = Object.fromEntries(version.texts.filter((t, i) => texts[i] !== t.text).map((t) => [t.id, texts[t.id] ?? t.text]));
  return (
    <Dialog title="Edit the words" onClose={onClose}>
      <p>This doesn't use the model, so it is ready in under a minute.</p>
      <form className="words" onSubmit={async (e) => {
        e.preventDefault();
        if (await run(() => api.add(project.id, { kind: "words", base: version.id, changes }))) onClose();
      }}>
        {version.texts.map((t, i) => (
          <label key={t.id}><span>{t.kind}</span>
            <input value={texts[i]} maxLength={300} onChange={(e) => setTexts(texts.map((old, j) => (j === i ? e.target.value : old)))} />
          </label>
        ))}
        <button type="submit" className="main" disabled={!Object.keys(changes).length}>Update video</button>
      </form>
    </Dialog>
  );
}

function RatioDialog({ project, version, run, onClose }: { project: Project; version: Version; run: Run; onClose: () => void }) {
  const [shape, setShape] = useState(version.shape);
  return (
    <Dialog title="Change the ratio" onClose={onClose}>
      <p>The picture is laid out again for the new shape. Nothing is cut off.</p>
      <RatioPicker value={shape} onChange={setShape} />
      <button type="button" className="main" disabled={shape === version.shape}
        onClick={async () => { if (await run(() => api.add(project.id, { kind: "ratio", base: version.id, shape }))) onClose(); }}>
        Make this version
      </button>
    </Dialog>
  );
}

function StyleDialog({ project, version, run, onClose }: { project: Project; version: Version; run: Run; onClose: () => void }) {
  const now = version.style ?? "night";
  const [style, setStyle] = useState(now);
  return (
    <Dialog title="Change the style" onClose={onClose}>
      <p>Only the colours change. This doesn't use the model.</p>
      <StylePicker value={style} onChange={setStyle} />
      <button type="button" className="main" disabled={style === now}
        onClick={async () => { if (await run(() => api.add(project.id, { kind: "style", base: version.id, style }))) onClose(); }}>
        Make this version
      </button>
    </Dialog>
  );
}

function VoiceDialog({ project, version, state, run, onClose }: { project: Project; version: Version; state: State; run: Run; onClose: () => void }) {
  const now = version.voice ?? "";
  const [voice, setVoice] = useState(now);
  return (
    <Dialog title="Read the text aloud" onClose={onClose}>
      <p>The voice reads the captions, and the video waits for it. Choose the language your video is written in.</p>
      <VoicePicker state={state} value={voice} onChange={setVoice} />
      {state.voice.installed && (
        <button type="button" className="main" disabled={voice === now}
          onClick={async () => { if (await run(() => api.add(project.id, { kind: "voice", base: version.id, voice }))) onClose(); }}>
          Make this version
        </button>
      )}
    </Dialog>
  );
}

/** The plan the model suggests. Nothing is drawn until the person is happy with it. */
function PlanEditor({ project, version, busy, run }: { project: Project; version: Version; busy: boolean; run: Run }) {
  const [lines, setLines] = useState(version.plan);
  const change = (i: number, text: string) => setLines(lines.map((old, j) => (j === i ? text : old)));
  return (
    <form className="plan" onSubmit={(e) => { e.preventDefault(); void run(() => api.usePlan(project.id, version.id, lines)); }}>
      <h2>Is this the video you want?</h2>
      <p>Change the steps, remove some, or add your own. Then the video is made from them.</p>
      <ol>
        {lines.map((line, i) => (
          <li key={i}>
            <textarea aria-label={`Step ${i + 1}`} rows={2} maxLength={160} value={line} onChange={(e) => change(i, e.target.value)} />
            {lines.length > 1 && <button type="button" className="plain" aria-label={`Remove step ${i + 1}`} onClick={() => setLines(lines.filter((_, j) => j !== i))}>Remove</button>}
          </li>
        ))}
      </ol>
      <div className="line">
        <button type="submit" className="main" disabled={busy || !lines.some((l) => l.trim())}>Make the video</button>
        {lines.length < 6 && <button type="button" onClick={() => setLines([...lines, ""])}>Add a step</button>}
      </div>
    </form>
  );
}

const QUALITIES = [["480p", "Low"], ["720p", "Medium"], ["1080p", "High"], ["1440p", "Very high"], ["4k", "Highest, slow"]] as const;

function SaveDialog({ project, version, run, onClose }: { project: Project; version: Version; run: Run; onClose: () => void }) {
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
        <button type="button" className="main" onClick={() => run(() => api.showOutput(project.id))}>Open output folder</button>
      </Dialog>
    );
  }
  return (
    <Dialog title="Save in another quality" onClose={onClose}>
      <p>The {version.quality} video is already in the output folder. This adds a second file.</p>
      <fieldset disabled={saving}><legend>Quality</legend><div className="options">
        {QUALITIES.map(([q, label]) => (
          <button key={q} type="button" aria-pressed={quality === q} onClick={() => setQuality(q)}><span>{label} <small>{q}</small></span></button>))}
      </div></fieldset>
      <fieldset disabled={saving}><legend>Motion</legend><div className="options">
        {[30, 60].map((f) => <button key={f} type="button" aria-pressed={fps === f} onClick={() => setFps(f)}><span>{f === 30 ? "Standard" : "Extra smooth"} <small>{f} fps</small></span></button>)}
      </div></fieldset>
      <button type="button" className="main" disabled={saving} onClick={save}>{saving ? "Saving\u2026" : "Save"}</button>
      {saving && (
        <div className="line">
          <p role="status">Drawing it in {quality}. Longer videos and 4k can take several minutes.</p>
          <button type="button" onClick={() => void api.stop()}>Stop</button>
        </div>
      )}
    </Dialog>
  );
}

export function Workspace({ project, state, job, usual, run }: { project: Project; state: State; job: Job | null; usual: number | null; run: Run }) {
  const latest = project.versions.at(-1)!;
  const [chosen, setChosen] = useState<string | null>(null);
  const [open, setOpen] = useState<"words" | "ratio" | "save" | "style" | "voice" | null>(null);
  const [subtitles, setSubtitles] = useState<string | null>(null);
  const [change, setChange] = useState("");
  const list = useRef<HTMLOListElement>(null);
  const count = project.versions.length;
  useEffect(() => { setChosen(null); setSubtitles(null); list.current?.lastElementChild?.scrollIntoView({ block: "nearest" }); }, [project.id, count]);

  const version = project.versions.find((v) => v.id === chosen) ?? latest;
  const working = job?.project === project.id && job.version === version.id && version.status === "working";
  const busy = job !== null;
  const again = () => run(() => api.add(project.id, { kind: "retry" }));

  return (
    <main className="workspace">
      <section className="talk" aria-label="Requests">
        <ol ref={list}>
          {project.versions.map((v, i) => (
            <li key={v.id}>
              <button type="button" aria-current={v.id === version.id} onClick={() => setChosen(v.id)}>
                <span className="request">{v.request}</span>
                <small>{v.status === "working" ? "Making it now" : v.status === "done" ? `Version ${i + 1}, ready in ${clock(v.took ?? 0)}` : v.status === "stopped" ? "Stopped" : v.status === "plan" ? "Waiting for you" : "Didn't work"}</small>
              </button>
            </li>
          ))}
        </ol>
        <form onSubmit={async (e) => {
          e.preventDefault();
          if (await run(() => api.add(project.id, { kind: "change", base: version.id, text: change }))) setChange("");
        }}>
          <label htmlFor="change">Ask for a change</label>
          <textarea id="change" rows={2} maxLength={400} value={change} onChange={(e) => setChange(e.target.value)}
            placeholder="For example: make the circle red"
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); e.currentTarget.form?.requestSubmit(); } }} />
          <button type="submit" className="main" disabled={busy || change.trim().length < 3 || !version.video}>Change it</button>
        </form>
        <Pictures items={(project.pictures ?? []).map((p, i) => ({ ...p, src: pictureUrl(project.id, i) }))} disabled={busy}
          onAdd={(p) => run(() => api.addPicture(project.id, p))} />
      </section>

      <section className="stage" aria-label="Video">
        {working && job ? <Working job={job} shape={version.shape} usual={version.kind === "new" || version.kind === "retry" ? usual : null} />
          : version.status === "plan" ? <PlanEditor key={version.id} project={project} version={version} busy={busy} run={run} />
          : version.video ? <video key={version.id} className="screen" src={videoUrl(project.id, version.id)} controls autoPlay loop={!version.voice} muted={!version.voice} playsInline />
          : <div className="screen empty"><p>{version.message ?? "There is no video here."}</p>
              <button type="button" className="main" disabled={busy} onClick={again}>Try again</button></div>}
        {version.video && <p className="where">Saved as <strong>{version.video.split("/").at(-1)}</strong></p>}
        {version.video && version.message && <p className="note">{version.message}</p>}
        {subtitles && version.video && <p className="note" role="status"><strong>{subtitles}</strong> is in the output folder. YouTube accepts this file as subtitles.</p>}
        {version.status !== "plan" && <Storyboard plan={working && job ? job.plan : version.plan} working={working} />}
        {version.video && (
          <div className="actions">
            <button type="button" className="main" onClick={() => run(() => api.showOutput(project.id))}>Open output folder</button>
            <button type="button" disabled={busy || !version.texts.length} onClick={() => setOpen("words")}>Edit words</button>
            <button type="button" disabled={busy} onClick={() => setOpen("ratio")}>Ratio</button>
            <button type="button" disabled={busy} onClick={() => setOpen("style")}>Style</button>
            <button type="button" disabled={busy} onClick={() => setOpen("voice")}>Voice</button>
            <button type="button" onClick={() => run(async () => setSubtitles((await api.subtitles(project.id, version.id)).name))}>Subtitles</button>
            <button type="button" disabled={busy} onClick={() => setOpen("save")}>Other quality</button>
            <button type="button" disabled={busy} onClick={again}>Try another version</button>
          </div>
        )}
        {version.details && <details className="details"><summary>Technical details</summary><pre>{version.details}</pre></details>}
      </section>

      {open === "words" && <WordsDialog project={project} version={version} run={run} onClose={() => setOpen(null)} />}
      {open === "ratio" && <RatioDialog project={project} version={version} run={run} onClose={() => setOpen(null)} />}
      {open === "style" && <StyleDialog project={project} version={version} run={run} onClose={() => setOpen(null)} />}
      {open === "voice" && <VoiceDialog project={project} version={version} state={state} run={run} onClose={() => setOpen(null)} />}
      {open === "save" && <SaveDialog project={project} version={version} run={run} onClose={() => setOpen(null)} />}
    </main>
  );
}
