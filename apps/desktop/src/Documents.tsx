import { useRef } from "react";
import type { Found, NewDocument } from "./api";
import { Icon } from "./icons";

const FIGURES: Record<string, string> = { trend: "a line through time", bars: "a bar chart", groups: "bars side by side", pie: "a pie chart", table: "a table" };

export type Attached = NewDocument & { found: Found };

/** The button for a file. What is in the file is read on this PC. */
export function AddDocument({ onFile }: { onFile: (file: File) => void }) {
  const field = useRef<HTMLInputElement>(null), name = "Add a document: PDF, Markdown, text or a CSV table";
  return (
    <>
      <button type="button" className="round" aria-label={name} title={name} onClick={() => field.current?.click()}><Icon name="file" /></button>
      <input ref={field} type="file" hidden accept=".pdf,.md,.markdown,.txt,.csv,.tsv" onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); e.target.value = ""; }} />
    </>
  );
}

/** The file with what was found in it, and ideas to click on. */
export function DocumentCard({ item, chosen, onIdea, onRemove }: { item: Attached; chosen: string; onIdea: (text: string) => void; onRemove: () => void }) {
  const { found } = item, parts = [found.words >= 40 && `${found.words.toLocaleString("en")} words`, found.tables.length > 0 && `${found.tables.length} ${found.tables.length === 1 ? "table" : "tables"}`].filter(Boolean);
  const figure = (i: number) => FIGURES[found.ideas[i]!.kind];
  return (
    <section className="document" aria-label={`Document: ${item.name}`}>
      <header><Icon name="file" /><strong>{item.name}</strong><small>{parts.join(", ")}</small>
        <button type="button" className="bare" aria-label={`Remove ${item.name}`} onClick={onRemove}><Icon name="close" /></button></header>
      <div className="ideas" role="group" aria-label="What should the video show?">
        {found.ideas.map((idea, i) => (
          <button key={idea.text} type="button" aria-pressed={chosen === idea.text} title={figure(i) && `Shown as ${figure(i)}`} onClick={() => onIdea(idea.text)}>
            <Icon name={idea.kind === "text" ? "text" : "table"} />{idea.text}</button>
        ))}
      </div>
    </section>
  );
}
