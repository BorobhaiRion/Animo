import { useState } from "react";
import { api, gigabytes, type Level, type Mode, type Model, type State, type Step } from "./api";
import { Icon } from "./icons";
import { Item, Menu } from "./Menu";

export type Run = (action: () => Promise<unknown>) => Promise<boolean>;

/** A planner alone cannot make a video. */
export const isReady = (state: State) => state.models.some((m) => m.installed && m.role !== "planner");
/** Thorough needs the main AI. Without it, videos are made the fast way. */
export const realMode = (state: State, mode: Mode): Mode => (state.team.ready ? mode : "fast");
const helperOf = (state: State) => state.models.find((m) => m.id === state.team.helper)!;

const MODES: Record<Mode, string> = { free: "Free", best: "Best of two", thorough: "Thorough", fast: "Fast" };

/** How a video is made, in words that say what people get. The names of the models are in the settings. */
export function ModeMenu({ state, mode, onChange, onMore }: { state: State; mode: Mode; onChange: (mode: Mode) => void; onMore: () => void }) {
  if (!isReady(state)) return <button type="button" className="pill quiet" onClick={onMore}><span className="words">Get the AI</span></button>;
  const now = realMode(state, mode), missing = helperOf(state);
  return (
    <Menu name="How the video is made" label={MODES[now]} className="pill quiet">
      {state.team.ready && <Item checked={now === "best"} hint="Plans two different videos and keeps the better one. Takes about twice as long" onChoose={() => onChange("best")}>{MODES.best}</Item>}
      <Item checked={now === "thorough"} onChoose={() => (state.team.ready ? onChange("thorough") : onMore())}
        hint={state.team.ready ? "Plans the video like a small play, then checks every picture" : `Better videos. Needs one more download, ${gigabytes(missing.size - missing.have)}`}>Thorough</Item>
      {state.team.ready && <Item checked={now === "free"} hint="The AI writes the whole animation itself. More surprising, and fails more often" onChoose={() => onChange("free")}>{MODES.free}</Item>}
      <Item checked={now === "fast"} hint="Writes everything in one go, with more mistakes" onChoose={() => onChange("fast")}>Fast</Item>
      <Item icon={<Icon name="settings" />} onChoose={onMore}>AI settings</Item>
    </Menu>
  );
}

/** What happens between an idea and a video, in the order in which it happens. */
const STEPS: { id: Step; name: string; text: string }[] = [
  { id: "read", name: "Understand", text: "Reads your idea closely and asks if something is unclear" },
  { id: "plan", name: "Plan the scene", text: "Finds the best picture for it and divides it into parts" },
  { id: "build", name: "Build", text: "Puts every part on the stage" },
  { id: "check", name: "Check", text: "Looks at the finished pictures" },
  { id: "draw", name: "Draw", text: "Draws what has no ready drawing, and makes the videos in Fast" },
];
const LEVELS: { id: Level; name: string; text: string }[] = [
  { id: "light", name: "Any PC", text: "From 8 GB of memory" }, { id: "standard", name: "Good PC", text: "16 GB of memory" },
  { id: "strong", name: "Strong PC", text: "32 GB of memory, better with a large graphics card" }, { id: "workstation", name: "Workstation", text: "64 GB of memory or more" },
];

/** Who does which step. Only models that are here and can do it are offered. */
export function StepList({ state, run }: { state: State; run: Run }) {
  const main = state.models.find((m) => m.role === "main")!;
  if (!main.installed) return null;
  return (
    <ol className="jobs" aria-label="Steps from an idea to a video">
      {STEPS.map((s) => {
        const able = state.models.filter((m) => m.installed && m.id !== main.id && m.jobs.includes(s.id));
        return (
          <li key={s.id}>
            <label htmlFor={`step-${s.id}`}><strong>{s.name}</strong><small>{s.text}</small></label>
            {able.length ? (
              <select id={`step-${s.id}`} value={state.settings.steps[s.id]} onChange={(e) => void run(() => api.useFor(s.id, e.target.value))}>
                <option value="">{main.name}</option>
                {able.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
              </select>
            ) : <span className="only">{main.name}</span>}
          </li>
        );
      })}
    </ol>
  );
}

const can = (m: Model) => (m.jobs.length === STEPS.length ? "Can do every step" : `For: ${STEPS.filter((s) => m.jobs.includes(s.id)).map((s) => s.name.toLowerCase()).join(", ")}`);

export function ModelList({ state, run }: { state: State; run: Run }) {
  const [link, setLink] = useState("");
  const { download } = state;
  return (
    <>
      {LEVELS.filter((l) => state.models.some((m) => m.level === l.id)).map((l) => (
      <section key={l.id} className="level" aria-label={l.name}>
      <h3 className="level-name">{l.name}<small>{l.text}{state.models.some((m) => m.level === l.id && m.fits) ? "" : ". More than this PC has"}</small></h3>
      <ul className="models">
        {state.models.filter((m) => m.level === l.id).map((m) => {
          const loading = download?.id === m.id && !download.error;
          const helps = m.role === "main", used = STEPS.filter((s) => state.settings.steps[s.id] === m.id), rest = m.jobs.filter((j) => state.settings.steps[j] !== m.id);
          return (
            <li key={m.id} className={m.installed && (helps || used.length) ? "active" : ""}>
              <div>
                <h3>{m.name}{helps ? <em>Main AI</em> : used.length > 0 ? <em>In use</em> : m.recommended && <em>Recommended</em>}</h3>
                <p>{m.summary} {can(m)}.</p>
                <small>{gigabytes(m.size)}. Needs {m.min_ram_gb} GB of memory{m.fits ? "" : ", more than this PC has"}. Licence: {m.license}.{m.tested || m.own ? "" : " We have not made videos with it yet."}</small>
              </div>
              {loading ? <button type="button" onClick={() => run(api.stopDownload)}>Stop</button>
                : !m.installed ? <button type="button" className={m.recommended ? "main" : ""} disabled={!m.fits && !m.have} title={m.fits ? undefined : "This PC has too little memory for it"} onClick={() => run(() => api.downloadModel(m.id))}>{m.have ? "Continue" : "Download"}</button>
                : !helps && (rest.length > 0
                  ? <button type="button" onClick={() => run(async () => { for (const j of rest) await api.useFor(j, m.id); })}>{m.jobs.length > 1 ? "Use for all its steps" : "Use it"}</button>
                  : <button type="button" onClick={() => run(async () => { for (const j of m.jobs) await api.useFor(j, ""); })}>Stop using it</button>)}
              {loading && (
                <div className="download">
                  <progress max={download.size} value={download.done} aria-label={`Downloading ${m.name}`} />
                  <span>{gigabytes(download.done)} of {gigabytes(download.size)}</span>
                </div>
              )}
              {download?.id === m.id && download.error && <p className="problem" role="alert">{download.error}</p>}
            </li>
          );
        })}
      </ul>
      </section>
      ))}
      <form className="link" onSubmit={async (e) => { e.preventDefault(); if (await run(() => api.addModel(link))) setLink(""); }}>
        <label htmlFor="link"><strong>Add another AI</strong><small>For experts: the link to a .gguf file on huggingface.co. Only the ones above are tested with this app.</small></label>
        <div><input id="link" type="url" required value={link} onChange={(e) => setLink(e.target.value)} placeholder="https://huggingface.co/…/model.gguf" /><button type="submit">Add</button></div>
      </form>
    </>
  );
}
