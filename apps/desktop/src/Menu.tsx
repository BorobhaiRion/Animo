import { createContext, useContext, useEffect, useId, useLayoutEffect, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { Icon } from "./icons";

const Close = createContext(() => {});

/** A button that opens a small list. The browser's own popover closes it on Escape or a click outside. */
export function Menu({ label, icon, name, children, className = "pill", arrow = true, panel = false, disabled }: {
  label?: ReactNode; icon?: ReactNode; name: string; children: ReactNode; className?: string; arrow?: boolean; panel?: boolean; disabled?: boolean;
}) {
  const id = useId();
  const button = useRef<HTMLButtonElement>(null), box = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false), [full, setFull] = useState(false);  // it keeps what is in it until it has faded away
  useEffect(() => {
    if (open) { setFull(true); return; }
    const timer = window.setTimeout(() => setFull(false), 160);
    return () => clearTimeout(timer);
  }, [open]);

  useLayoutEffect(() => {
    if (!open) return;
    const b = button.current!.getBoundingClientRect(), p = box.current!, gap = 6, edge = 10;
    const below = innerHeight - b.bottom - gap - edge, above = b.top - gap - edge;
    const up = p.scrollHeight > below && above > below;
    p.style.maxHeight = `${Math.max(120, up ? above : below)}px`;
    p.style.left = `${Math.max(edge, Math.min(b.left, innerWidth - p.offsetWidth - edge))}px`;
    p.style.top = up ? "auto" : `${b.bottom + gap}px`;
    p.style.bottom = up ? `${innerHeight - b.top + gap}px` : "auto";
    p.style.transformOrigin = `${b.left + b.width / 2 - parseFloat(p.style.left)}px ${up ? "100%" : "0"}`;  // it grows out of its button
    p.dataset.ready = "";
    (p.querySelector<HTMLElement>('[aria-checked="true"]') ?? p.querySelector<HTMLElement>("button, input, select"))?.focus();
  }, [open]);
  const keys = (e: KeyboardEvent) => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (!step || panel) return;
    e.preventDefault();
    const items = [...box.current!.querySelectorAll<HTMLElement>("button:not(:disabled)")];
    items[(items.indexOf(document.activeElement as HTMLElement) + step + items.length) % items.length]?.focus();
  };

  return (
    <>
      <button ref={button} type="button" className={className} popoverTarget={id} aria-haspopup={panel ? "dialog" : "menu"} aria-expanded={open} aria-label={typeof label === "string" && label !== name ? `${name}: ${label}` : name} title={name} disabled={disabled}>
        {icon}{label !== undefined && <span className="words">{label}</span>}{arrow && <Icon name="down" />}
      </button>
      <div ref={box} id={id} popover="auto" className={panel ? "menu panel" : "menu"} role={panel ? "dialog" : "menu"} aria-label={name} onKeyDown={keys}
        onBeforeToggle={(e) => { if (e.newState === "closed") delete e.currentTarget.dataset.ready; }} onToggle={(e) => setOpen(e.newState === "open")}>
        <Close value={() => box.current?.hidePopover()}>{(open || full) && children}</Close>
      </div>
    </>
  );
}

/** One line of a menu. With "checked" it is one of several choices. */
export function Item({ children, hint, icon, checked, onChoose, disabled }: {
  children: ReactNode; hint?: ReactNode; icon?: ReactNode; checked?: boolean; onChoose: () => void; disabled?: boolean;
}) {
  const close = useContext(Close);
  return (
    <button type="button" className="item" role={checked === undefined ? "menuitem" : "menuitemradio"} aria-checked={checked} disabled={disabled}
      onClick={() => { close(); onChoose(); }}>
      {icon && <span className="picture">{icon}</span>}
      <span className="name">{children}{hint && <small>{hint}</small>}</span>
      {checked && <Icon name="check" />}
    </button>
  );
}

