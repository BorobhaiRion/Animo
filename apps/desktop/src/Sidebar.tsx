import { useState } from "react";
import { api, gigabytes, posterUrl, type Listed, type State } from "./api";
import { Dialog } from "./Dialog";
import { Icon, Wave } from "./icons";
import { Item, Menu } from "./Menu";
import type { Run } from "./Models";
import { megabytes } from "./Options";

function RenameDialog({ project, run, onClose }: { project: Listed; run: Run; onClose: () => void }) {
  const [title, setTitle] = useState(project.title);
  return (
    <Dialog title="Rename project" onClose={onClose}>
      <form onSubmit={async (e) => { e.preventDefault(); if (await run(() => api.rename(project.id, title))) onClose(); }}>
        <input aria-label="Project name" value={title} maxLength={60} autoFocus onFocus={(e) => e.target.select()} onChange={(e) => setTitle(e.target.value)} />
        <footer><button type="button" onClick={onClose}>Cancel</button><button type="submit" className="main" disabled={!title.trim()}>Rename</button></footer>
      </form>
    </Dialog>
  );
}

/** What can be done with a project, next to its name in the list and at the top of the page. */
export function ProjectMenu({ project, busy, run, onRemoved, withName = false }: { project: Listed; busy: boolean; run: Run; onRemoved: () => void; withName?: boolean }) {
  const [renaming, setRenaming] = useState(false);
  return (
    <>
      <Menu name={`Options for ${project.title}`} className={withName ? "title" : "bare"} arrow={withName} label={withName ? project.title : undefined} icon={withName ? undefined : <Icon name="dots" />}>
        {!project.missing && <Item icon={<Icon name="folder" />} onChoose={() => void run(() => api.showOutput(project.id))}>Show in folder</Item>}
        {!project.missing && <Item icon={<Icon name="pen" />} disabled={busy} onChoose={() => setRenaming(true)}>Rename</Item>}
        <Item icon={<Icon name="close" />} hint="The folder stays on your PC" disabled={busy} onChoose={() => void run(async () => { await api.forget(project.id); onRemoved(); })}>Remove from list</Item>
      </Menu>
      {renaming && <RenameDialog project={project} run={run} onClose={() => setRenaming(false)} />}
    </>
  );
}

const DAY = 86400;
function byAge(projects: Listed[]) {
  const midnight = new Date().setHours(0, 0, 0, 0) / 1000;
  const groups: [string, Listed[]][] = [
    ["Today", projects.filter((p) => p.changed >= midnight)],
    ["Last 7 days", projects.filter((p) => p.changed < midnight && p.changed >= midnight - 7 * DAY)],
    ["Older", projects.filter((p) => p.changed < midnight - 7 * DAY)],
  ];
  return groups.filter(([, rows]) => rows.length);
}

export function Sidebar({ state, opened, run, onOpen, onSoon, onSettings, onHide }: {
  state: State; opened: string | null; run: Run; onSoon: (id: string) => void; onOpen: (id: string | null) => void; onSettings: () => void; onHide: () => void;
}) {
  const { download } = state;
  return (
    <nav aria-label="Projects">
      <header><Wave /><strong>Manim-Claw</strong><button type="button" className="bare" aria-label="Hide sidebar" title="Hide sidebar" onClick={onHide}><Icon name="sidebar" /></button></header>
      <button type="button" className="entry" aria-current={!opened} onClick={() => onOpen(null)}><Icon name="write" />New video</button>
      <div className="projects">
        {byAge(state.projects).map(([name, rows]) => (
          <section key={name}><h2>{name}</h2><ul>
            {rows.map((p) => (
              <li key={p.id} className={p.id === opened ? "active" : ""}>
                <button type="button" className="entry" aria-current={p.id === opened} title={p.title} onPointerEnter={() => onSoon(p.id)} onFocus={() => onSoon(p.id)} onClick={() => onOpen(p.id)}>
                  {p.poster ? <img src={posterUrl(p.id, p.poster)} alt="" /> : <span className="still"><Icon name="video" /></span>}
                  <span className="name">{p.title}{p.missing && <small>Folder not found</small>}</span>
                  {state.job?.project === p.id ? <span className="pulse" role="img" aria-label="Being made" title="Being made" />
                    : state.waiting.includes(p.id) && <span className="pulse next" role="img" aria-label="Waiting" title="Waiting for its turn" />}
                </button>
                <ProjectMenu project={p} busy={state.job?.project === p.id || state.waiting.includes(p.id)} run={run} onRemoved={() => { if (p.id === opened) onOpen(null); }} />
              </li>
            ))}
          </ul></section>
        ))}
        {!state.projects.length && <p className="none">Your videos will appear here.</p>}
      </div>
      {download && !download.error && (
        <div className="loading" role="status">{download.id === "voice" ? "Getting the voices" : download.id === "listen" ? "Getting voice input" : "Downloading the AI"}
          <progress max={download.size} value={download.done} aria-label="Download" /><small>{megabytes(download.done)} of {download.size < 1e9 ? megabytes(download.size) : gigabytes(download.size)}</small></div>
      )}
      <button type="button" className="entry" onClick={onSettings}><Icon name="settings" />Settings</button>
    </nav>
  );
}
