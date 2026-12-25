import { useState } from "react";
import { api, gigabytes, type State } from "./api";
import { Icon } from "./icons";
import { Item, Menu } from "./Menu";

export type Run = (action: () => Promise<unknown>) => Promise<boolean>;

/** The model's name in the message box. A click offers the models that are ready to use. */
export function ModelMenu({ state, run, onMore }: { state: State; run: Run; onMore: () => void }) {
  const now = state.models.find((m) => m.id === state.settings.model);
  return (
    <Menu name="AI model" label={now?.installed ? now.name : "Get a model"} className="pill quiet">
      {state.models.filter((m) => m.installed).map((m) => (
        <Item key={m.id} checked={m.id === now?.id} hint={m.summary} disabled={state.job !== null && m.id !== now?.id} onChoose={() => void run(() => api.chooseModel(m.id))}>{m.name}</Item>
      ))}
      <Item icon={<Icon name="chip" />} onChoose={onMore}>All models</Item>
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
          const active = state.settings.model === m.id && m.installed;
          return (
            <li key={m.id} className={active ? "active" : ""}>
              <div>
                <h3>{m.name}{m.recommended && <em>Best for this PC</em>}</h3>
                <p>{m.summary}</p>
                <small>{gigabytes(m.size)}. Needs {m.min_ram_gb} GB of memory{m.fits ? "" : ", more than this PC has"}. Licence: {m.license}.</small>
              </div>
              {active ? <span className="using"><Icon name="check" />In use</span>
                : loading ? <button type="button" onClick={() => run(api.stopDownload)}>Stop</button>
                : m.installed ? <button type="button" onClick={() => run(() => api.chooseModel(m.id))}>Use this</button>
                : <button type="button" onClick={() => run(() => api.downloadModel(m.id))}>{m.have ? "Continue" : "Download"}</button>}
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
        <label htmlFor="link"><strong>Add another model</strong><small>Paste the link to a .gguf file on huggingface.co. Only the models above are tested with this app.</small></label>
        <div><input id="link" type="url" required value={link} onChange={(e) => setLink(e.target.value)} placeholder="https://huggingface.co/…/model.gguf" /><button type="submit">Add</button></div>
      </form>
    </>
  );
}
