import { flushSync } from "react-dom";

export const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Change what is on the screen so that things glide to their new place. What belongs together has the same "view-transition-name" in the style sheet. */
export function glide(change: () => void) {
  if (!document.startViewTransition || document.hidden || calm()) return change();
  let done = false;
  const once = () => { if (!done) { done = true; flushSync(change); } };
  try {
    document.startViewTransition(once).finished.catch(once);  // the change is what counts, the movement is a gift
  } catch {
    once();
  }
}
