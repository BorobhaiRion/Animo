import { useCallback, useEffect, useRef, useState } from "react";
import { api, CHANGED, type Project, type State } from "./api";
import { Home } from "./Home";
import { Icon } from "./icons";
import { glide } from "./motion";
import { Settings, type Tab } from "./Settings";
import { Shapes } from "./Shapes";
import { ProjectMenu, Sidebar } from "./Sidebar";
import { Thread } from "./Thread";

const NARROW = "(max-width: 820px)";

/** What the page looks like, in short. If this changes, things glide to their new place. */
const looks = (p: Project | null) => (p ? `${p.id} ${p.versions.length} ${p.versions.at(-1)?.status}` : "");

/** A popover, because it has to be readable on top of an open dialog too. */
function Toast({ text, onHide }: { text: string; onHide: () => void }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    box.current?.showPopover();
    const timer = window.setTimeout(onHide, 12000);
    return () => clearTimeout(timer);
  }, []);
  return <div ref={box} popover="manual" className="toast" role="alert">{text}<button type="button" className="bare" aria-label="Hide" onClick={onHide}><Icon name="close" /></button></div>;
}

export function App() {
  const [state, setState] = useState<State | null>(null);
  const [project, setProject] = useState<Project | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [settings, setSettings] = useState<Tab | null>(null);
  const [side, setSide] = useState(() => !matchMedia(NARROW).matches);
  const opened = useRef<string | null>(null);
  const shown = useRef<Project | null>(null), known = useRef(new Map<string, Project>());  // projects seen before open at once

  const show = useCallback((next: Project | null) => {
    if (next) known.current.set(next.id, next);
    const change = () => setProject(next);
    if (looks(shown.current) === looks(next)) change(); else glide(change);
    shown.current = next;
  }, []);

  const refresh = useCallback(async () => {
    const next = await api.state();
    setState(next);
    if (opened.current) {
      const id = opened.current;
      const fresh = await api.project(id);
      if (opened.current === id) show(fresh);
    }
    return next;
  }, [show]);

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

  useEffect(() => {
    const now = () => void refresh().catch(() => undefined);  // the loop above reports problems
    addEventListener(CHANGED, now);
    return () => removeEventListener(CHANGED, now);
  }, [refresh]);

  const theme = state?.settings.defaults.theme ?? "system";
  useEffect(() => { if (state) { document.documentElement.dataset.theme = theme; localStorage.setItem("theme", theme); } }, [theme, !state]);

  // The name of the window tells when a video is ready, for people who do something else meanwhile.
  const working = state ? state.job !== null : false, was = useRef(false);
  useEffect(() => {
    if (working) document.title = "Making your video…";
    else document.title = was.current && document.hidden ? "Your video is ready" : "Manim-Claw";
    was.current = working;
    const seen = () => { if (!document.hidden && !was.current) document.title = "Manim-Claw"; };
    const leaving = (e: BeforeUnloadEvent) => e.preventDefault();  // closing the window would stop the video
    document.addEventListener("visibilitychange", seen);
    if (working) addEventListener("beforeunload", leaving);
    return () => { document.removeEventListener("visibilitychange", seen); removeEventListener("beforeunload", leaving); };
  }, [working]);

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
    if (matchMedia(NARROW).matches) setSide(false);
    if (!id || known.current.has(id)) show(id ? known.current.get(id)! : null);
    void run(async () => undefined);
  };
  const soon = (id: string) => { if (!known.current.has(id)) api.project(id).then((p) => known.current.set(id, p), () => undefined); };  // the pointer is on it
  const openFolder = () => void run(async () => {
    const { id } = await api.openProject();
    if (id) { opened.current = id; setSettings(null); }
  });

  if (!state) return error ? <p className="starting" role="alert">{error}</p> : <div className="app" role="status" aria-label="Opening Manim-Claw"><div className="side" /><div className="stage" /></div>;
  const listed = state.projects.find((p) => p.id === project?.id), page = project;  // what is on the screen stays there until the next page is loaded

  return (
    <>
    <Shapes calm={!!page} />
    <div className={side ? "app" : "app closed"}>
      <div className="side" inert={!side}><Sidebar state={state} opened={opened.current} run={run} onOpen={open} onSoon={soon} onSettings={() => setSettings("general")} onHide={() => setSide(false)} /></div>
      {side && <div className="shade" onClick={() => setSide(false)} />}
      <div className="stage">
        <header className="top">
          {!side && <button type="button" className="bare" aria-label="Show sidebar" title="Show sidebar" onClick={() => setSide(true)}><Icon name="sidebar" /></button>}
          {!side && <button type="button" className="bare" aria-label="New video" title="New video" onClick={() => open(null)}><Icon name="write" /></button>}
          {listed && <ProjectMenu key={listed.id} project={listed} busy={state.job?.project === listed.id || state.waiting.includes(listed.id)} run={run} onRemoved={() => open(null)} withName />}
        </header>
        {page
          ? <Thread key={page.id} project={page} state={state} run={run} />
          : <Home state={state} run={run} onModels={() => setSettings("model")} onShowJob={() => open(state.job?.project ?? null)}
              onMake={(video) => run(async () => { const { id } = await api.create(video); opened.current = id; show(await api.project(id)); })} />}
      </div>
      {error && <Toast key={error} text={error} onHide={() => setError(null)} />}
      {settings && <Settings state={state} run={run} start={settings} onOpen={openFolder} onClose={() => setSettings(null)} />}
    </div>
    </>
  );
}
