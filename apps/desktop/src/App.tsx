import { useCallback, useEffect, useRef, useState } from "react";
import { api, type Project, type State } from "./api";
import { Home } from "./Home";
import { ModelMenu } from "./ModelMenu";
import { Workspace } from "./Workspace";

export function App() {
  const [state, setState] = useState<State | null>(null);
  const [project, setProject] = useState<Project | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [models, setModels] = useState(false);
  const opened = useRef<string | null>(null);

  const refresh = useCallback(async () => {
    const next = await api.state();
    setState(next);
    if (opened.current) {
      const id = opened.current;
      const fresh = await api.project(id);
      if (opened.current === id) setProject(fresh);
    }
    return next;
  }, []);

  // Ask often while something is happening, rarely otherwise.
  useEffect(() => {
    let timer = 0, ended = false;
    const loop = async () => {
      let wait = 3000;
      try {
        const next = await refresh();
        if (next.job || next.download) wait = 600;
      } catch (problem) {
        setError((problem as Error).message);
      }
      if (!ended) timer = window.setTimeout(loop, wait);
    };
    void loop();
    return () => { ended = true; clearTimeout(timer); };
  }, [refresh, state?.job !== null, state?.download !== null]);

  const run = useCallback(async (action: () => Promise<unknown>) => {
    setError(null);
    try {
      await action();
      await refresh();
      return true;
    } catch (problem) {
      setError((problem as Error).message);
      return false;
    }
  }, [refresh]);

  const open = (id: string | null) => {
    opened.current = id;
    setProject(null);
    if (id) void run(async () => undefined);
  };

  if (!state) return <p className="starting" role="status">{error ?? "Opening Manim-Claw…"}</p>;
  const model = state.models.find((m) => m.id === state.settings.model);

  return (
    <div className="app">
      <nav aria-label="Projects">
        <button type="button" className="new" aria-current={!opened.current} onClick={() => open(null)}>New video</button>
        <button type="button" className="plain" onClick={() => void run(async () => {
          const { id } = await api.openProject();
          if (id) { opened.current = id; setProject(null); }
        })}>Open project</button>
        <ul>
          {state.projects.map((p) => (
            <li key={p.id}>
              <button type="button" aria-current={p.id === opened.current} onClick={() => open(p.id)}>{p.title}{p.missing && <small> Folder not found</small>}</button>
              {p.id === opened.current && state.job?.project !== p.id && (
                <button type="button" className="plain" aria-label={`Remove ${p.title} from the list`} title="The folder and its videos stay on your PC"
                  onClick={() => { opened.current = null; setProject(null); void run(() => api.forget(p.id)); }}>Remove from list</button>
              )}
            </li>
          ))}
        </ul>
        <button type="button" className="model" onClick={() => setModels(true)}><small>Model</small>{model?.installed ? model.name : "Not downloaded yet"}</button>
      </nav>
      {error && <p className="problem banner" role="alert">{error} <button type="button" className="plain" onClick={() => setError(null)}>Hide</button></p>}
      {opened.current
        ? project && <Workspace project={project} state={state} job={state.job} usual={state.usual} run={run} />
        : <Home state={state} busy={state.job !== null} ready={!!model?.installed} modelName={model?.name ?? ""} place={state.settings.place}
            onModel={() => setModels(true)} onPlace={() => void run(api.choosePlace)}
            onMake={(video) => void run(async () => { opened.current = (await api.create(video)).id; })} />}
      {models && <ModelMenu state={state} run={run} onClose={() => setModels(false)} />}
    </div>
  );
}
