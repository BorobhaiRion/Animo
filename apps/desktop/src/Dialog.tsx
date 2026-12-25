import { useEffect, useRef, type ReactNode } from "react";
import { Icon } from "./icons";

/** A real dialog element: Escape closes it and the keyboard stays inside. */
export function Dialog({ title, onClose, children, className = "" }: { title: string; onClose: () => void; children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { ref.current?.showModal(); }, []);
  return (
    <dialog ref={ref} className={className} aria-label={title} onClose={onClose} onMouseDown={(e) => e.target === ref.current && ref.current?.close()}>
      <div className="dialog">
        <header><h2>{title}</h2><button type="button" className="bare" aria-label="Close" onClick={() => ref.current?.close()}><Icon name="close" /></button></header>
        {children}
      </div>
    </dialog>
  );
}
