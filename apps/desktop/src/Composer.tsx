import { useLayoutEffect, useRef, type FormEvent, type ReactNode } from "react";
import { Icon } from "./icons";

/** The message box, the same on the start screen and in a project. */
export function Composer({ value, onChange, label, placeholder, most, ready, onSend, onStop, tools, above, focus }: {
  value: string; onChange: (text: string) => void; label: string; placeholder: string; most: number;
  ready: boolean; onSend: () => void; onStop?: () => void; tools: ReactNode; above?: ReactNode; focus?: boolean;
}) {
  const field = useRef<HTMLTextAreaElement>(null);
  useLayoutEffect(() => {  // grows with the text
    const f = field.current!;
    f.style.height = "0";
    f.style.height = `${Math.min(f.scrollHeight, 220)}px`;
  }, [value]);
  const submit = (e: FormEvent) => { e.preventDefault(); if (ready) onSend(); };
  return (
    <form className="composer" onSubmit={submit} onMouseDown={(e) => { if (e.target === e.currentTarget) { e.preventDefault(); field.current?.focus(); } }}>
      {above}
      <textarea ref={field} aria-label={label} placeholder={placeholder} rows={1} maxLength={most} value={value} autoFocus={focus}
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
