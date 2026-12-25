import { useState } from "react";
import { api, gigabytes, type State } from "./api";
import { Dialog } from "./Dialog";

export function ModelMenu({ state, run, onClose }: { state: State; run: (action: () => Promise<unknown>) => Promise<boolean>; onClose: () => void }) {
  const [link, setLink] = useState("");
  const { download } = state;
  return (
    <Dialog title="Choose a model" onClose={onClose}>
      <p>The model writes your animations. It runs on this PC, so nothing you type leaves it.</p>
      <ul className="models">
        {state.models.map((m) => {
          const loading = download?.id === m.id;
          const active = state.settings.model === m.id && m.installed;
          return (
            <li key={m.id} className={active ? "active" : ""}>
              <div>
                <strong>{m.name}</strong> {m.recommended && <em>Best for this PC</em>}
                <p>{m.summary}</p>
                <small>{gigabytes(m.size)}. Needs {m.min_ram_gb} GB of memory{m.fits ? "." : ", more than this PC has."} Licence: {m.license}.</small>
                {loading && !download.error && (
                  <div className="download">
                    <progress max={download.size} value={download.done} aria-label={`Downloading ${m.name}`} />
                    <span>{gigabytes(download.done)} of {gigabytes(download.size)}</span>
                  </div>
                )}
                {loading && download.error && <p className="problem" role="alert">{download.error}</p>}
              </div>
              {active ? <span className="using">In use</span>
                : loading && !download.error ? <button type="button" onClick={() => run(api.stopDownload)}>Stop</button>
                : m.installed ? <button type="button" onClick={() => run(() => api.chooseModel(m.id))}>Use this</button>
                : <button type="button" onClick={() => run(() => api.downloadModel(m.id))}>{m.have ? "Continue" : "Download"}</button>}
            </li>
          );
        })}
      </ul>
      <details>
        <summary>Add another model</summary>
        <form onSubmit={async (e) => { e.preventDefault(); if (await run(() => api.addModel(link))) setLink(""); }}>
          <label htmlFor="link">Link to a .gguf file on huggingface.co</label>
          <div className="line">
            <input id="link" type="url" required value={link} onChange={(e) => setLink(e.target.value)} placeholder="https://huggingface.co/…/model.gguf" />
            <button type="submit">Add</button>
          </div>
        </form>
      </details>
    </Dialog>
  );
}
