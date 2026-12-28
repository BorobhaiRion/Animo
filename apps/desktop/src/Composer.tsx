import { useLayoutEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { Icon } from "./icons";

/** Spelling and writing help of the browser can send the text to its maker. Nothing typed here may leave the PC. */
export const PRIVATE = { spellCheck: false, autoComplete: "off", writingsuggestions: "false", "data-ms-editor": "false" } as object;

export const READABLE = /\.(pdf|md|markdown|txt|csv|tsv)$/i;

/** The message box, the same on the start screen and in a project. */
export function Composer({ value, onChange, label, placeholder, most, ready, onSend, onStop, onPhoto, onDocument, tools, above, focus }: {
  value: string; onChange: (text: string) => void; label: string; placeholder: string; most: number;
  ready: boolean; onSend: () => void; onStop?: () => void; onPhoto: (photo: File) => void; onDocument?: (file: File) => void; tools: ReactNode; above?: ReactNode; focus?: boolean;
}) {
  const field = useRef<HTMLTextAreaElement>(null);
  const [over, setOver] = useState(false);
  const photo = (files: DataTransfer) => { const found = [...files.files].find((f) => f.type.startsWith("image/")); if (found) { onPhoto(found); return true; }
    const text = onDocument && [...files.files].find((f) => READABLE.test(f.name)); if (text) onDocument(text); return !!text; };
  const pasted = (words: string) => {  // a table from a spreadsheet, or more than fits into the box
    if (!onDocument || !(words.length > most || /^[^\n]*\t[^\n]*\n[^\n]*\t/.test(words) || /^\s*\|.+\|\s*\n\s*\|[\s:|-]+\|/m.test(words))) return false;
    onDocument(new File([words], "Pasted text.md", { type: "text/markdown" })); return true; };
  useLayoutEffect(() => {  // grows with the text
    const f = field.current!;
    f.style.height = "0";
    f.style.height = `${Math.min(f.scrollHeight, 220)}px`;
  }, [value]);
  const submit = (e: FormEvent) => { e.preventDefault(); if (ready) onSend(); };
  return (
    <form className={over ? "composer over" : "composer"} onSubmit={submit}
      onDragOver={(e) => { if (e.dataTransfer.types.includes("Files")) { e.preventDefault(); setOver(true); } }} onDragLeave={() => setOver(false)}
      onDrop={(e) => { setOver(false); if (e.dataTransfer.files.length) { e.preventDefault(); photo(e.dataTransfer); } }}
      onPaste={(e) => { if (photo(e.clipboardData) || pasted(e.clipboardData.getData("text/plain"))) e.preventDefault(); }}
      onMouseDown={(e) => { if (e.target === e.currentTarget) { e.preventDefault(); field.current?.focus(); } }}>
      {above}
      <textarea ref={field} {...PRIVATE} aria-label={label} placeholder={placeholder} rows={1} maxLength={most} value={value} autoFocus={focus}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) submit(e); }} />
      <div className="tools">
        {tools}
        {onStop
          ? <button type="button" className="send" aria-label="Stop" title="Stop" onClick={onStop}><Icon name="stop" /></button>
          : <button type="submit" className="send" aria-label="Send" title="Send" disabled={!ready}><Icon name="send" /></button>}
      </div>
    </form>
  );
}
