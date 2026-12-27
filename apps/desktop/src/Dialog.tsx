import { useEffect, useRef, type ReactNode } from "react";
import { Icon } from "./icons";

/** A real dialog element: Escape closes it and the keyboard stays inside. It leaves as quickly as it comes. */
export function Dialog({ title, onClose, children, className = "" }: { title: string; onClose: () => void; children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { ref.current?.showModal(); }, []);
  const leave = () => {
    const box = ref.current!;
    if (box.dataset.leaving === undefined) { box.dataset.leaving = ""; window.setTimeout(() => box.close(), 140); }
  };
  return (
    <dialog ref={ref} className={className} aria-label={title} onClose={onClose} onCancel={(e) => { if (e.target === ref.current) { e.preventDefault(); leave(); } }} onMouseDown={(e) => e.target === ref.current && leave()}>
      <div className="dialog">
        <header><h2>{title}</h2><button type="button" className="bare" aria-label="Close" onClick={leave}><Icon name="close" /></button></header>
        {children}
      </div>
    </dialog>
  );
}
