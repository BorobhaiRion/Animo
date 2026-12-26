import { useState } from "react";
import { api, gigabytes, type Mode, type State } from "./api";
import { Icon } from "./icons";
import { Item, Menu } from "./Menu";

export type Run = (action: () => Promise<unknown>) => Promise<boolean>;

/** A planner alone cannot make a video. */
export const isReady = (state: State) => state.models.some((m) => m.installed && m.role !== "planner");
/** Thorough needs the main AI. Without it, videos are made the fast way. */
export const realMode = (state: State, mode: Mode): Mode => (state.team.ready ? mode : "fast");
const helperOf = (state: State) => state.models.find((m) => m.id === state.team.helper)!;

/** How a video is made, in words that say what people get. The names of the models are in the settings. */
export function ModeMenu({ state, mode, onChange, onMore }: { state: State; mode: Mode; onChange: (mode: Mode) => void; onMore: () => void }) {
  if (!isReady(state)) return <button type="button" className="pill quiet" onClick={onMore}><span className="words">Get the AI</span></button>;
  const now = realMode(state, mode), missing = helperOf(state);
  return (
    <Menu name="How the video is made" label={now === "thorough" ? "Thorough" : "Fast"} className="pill quiet">
      <Item checked={now === "thorough"} onChoose={() => (state.team.ready ? onChange("thorough") : onMore())}
        hint={state.team.ready ? "Plans the video like a small play, then checks every picture" : `Better videos. Needs one more download, ${gigabytes(missing.size - missing.have)}`}>Thorough</Item>
      <Item checked={now === "fast"} hint="Writes everything in one go, with more mistakes" onChoose={() => onChange("fast")}>Fast</Item>
      <Item icon={<Icon name="settings" />} onChoose={onMore}>AI settings</Item>
    </Menu>
  );
}

export function ModelList({ state, run }: { state: State; run: Run }) {
  const [link, setLink] = useState("");
  const { download } = state;
  return (
    <>
      <ul className="models">
        {state.models.map((m) => {
          const loading = download?.id === m.id && !download.error;
          const writes = state.settings.model === m.id && m.installed, helps = state.team.helper === m.id, plans = state.settings.planner === m.id;
          return (
            <li key={m.id} className={(helps && m.installed) || writes || plans ? "active" : ""}>
              <div>
                <h3>{m.name}{helps ? <em>Main AI</em> : plans ? <em>Planner</em> : writes && <em>Artist</em>}</h3>
                <p>{m.summary}</p>
                <small>{gigabytes(m.size)}. Needs {m.min_ram_gb} GB of memory{m.fits ? "" : ", more than this PC has"}. Licence: {m.license}.</small>
              </div>
              {loading ? <button type="button" onClick={() => run(api.stopDownload)}>Stop</button>
                : !m.installed ? <button type="button" className={m.recommended ? "main" : ""} onClick={() => run(() => api.downloadModel(m.id))}>{m.have ? "Continue" : "Download"}</button>
                : m.role === "planner" ? <button type="button" onClick={() => run(() => api.usePlanner(plans ? "" : m.id))}>{plans ? "Stop using it" : "Use as planner"}</button>
                : !writes && !helps && <button type="button" onClick={() => run(() => api.chooseModel(m.id))}>Use as artist</button>}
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
      <form className="link" onSubmit={async (e) => { e.preventDefault(); if (await run(() => api.addModel(link))) setLink(""); }}>
        <label htmlFor="link"><strong>Add another AI</strong><small>For experts: the link to a .gguf file on huggingface.co. Only the ones above are tested with this app.</small></label>
        <div><input id="link" type="url" required value={link} onChange={(e) => setLink(e.target.value)} placeholder="https://huggingface.co/…/model.gguf" /><button type="submit">Add</button></div>
      </form>
    </>
  );
}
