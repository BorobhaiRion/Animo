import { useEffect, useRef, useState, type FormEvent, type PointerEvent } from "react";
import { createPortal } from "react-dom";
import type { NewPicture } from "./api";
import { Dialog } from "./Dialog";
import { Icon } from "./icons";
import { Segments } from "./Options";

const VIEW = 200; // size of the round window on screen, in pixels
const HEAD = 512; // size of a saved head
const LARGEST = 1280; // longer side of a saved picture

type Place = { zoom: number; x: number; y: number }; // x and y move the picture's middle, in parts of the window

/** Draw the photo so that at zoom 1 it just fills the square. */
function drawHead(canvas: HTMLCanvasElement, image: ImageBitmap, { zoom, x, y }: Place) {
  const size = canvas.width, scale = (size / Math.min(image.width, image.height)) * zoom;
  const w = image.width * scale, h = image.height * scale, pen = canvas.getContext("2d")!;
  pen.clearRect(0, 0, size, size);
  pen.imageSmoothingQuality = "high";
  pen.drawImage(image, size / 2 - w / 2 + x * size, size / 2 - h / 2 + y * size, w, h);
}

/** Keep the photo over the whole window, so no empty corner can appear. */
function keepInside(image: ImageBitmap, { zoom, x, y }: Place): Place {
  const short = Math.min(image.width, image.height);
  const limit = (side: number) => ((side / short) * zoom - 1) / 2;
  const clamp = (v: number, most: number) => Math.min(most, Math.max(-most, v));
  return { zoom, x: clamp(x, limit(image.width)), y: clamp(y, limit(image.height)) };
}

function toPng(image: ImageBitmap, use: NewPicture["use"], place: Place): string {
  const canvas = document.createElement("canvas");
  if (use === "head") {
    canvas.width = canvas.height = HEAD;
    drawHead(canvas, image, place);
  } else {
    const scale = Math.min(1, LARGEST / Math.max(image.width, image.height));
    canvas.width = Math.max(1, Math.round(image.width * scale));
    canvas.height = Math.max(1, Math.round(image.height * scale));
    const pen = canvas.getContext("2d")!;
    pen.imageSmoothingQuality = "high";
    pen.drawImage(image, 0, 0, canvas.width, canvas.height);
  }
  return canvas.toDataURL("image/png");
}

function HeadCropper({ image, place, onChange }: { image: ImageBitmap; place: Place; onChange: (p: Place) => void }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const grip = useRef<{ x: number; y: number; from: Place } | null>(null);
  useEffect(() => { if (canvas.current) drawHead(canvas.current, image, place); }, [image, place]);
  const set = (p: Place) => onChange(keepInside(image, p));
  const zoomTo = (wanted: number) => {  // what is in the middle stays in the middle
    const zoom = Math.min(6, Math.max(1, wanted)), change = zoom / place.zoom;
    set({ zoom, x: place.x * change, y: place.y * change });
  };
  const move = (e: PointerEvent) => {
    if (grip.current) set({ ...place, x: grip.current.from.x + (e.clientX - grip.current.x) / VIEW, y: grip.current.from.y + (e.clientY - grip.current.y) / VIEW });
  };
  return (
    <div className="cropper">
      <canvas ref={canvas} width={VIEW * 2} height={VIEW * 2} tabIndex={0} role="img" aria-label="Your photo. Drag it, or use the arrow keys, until the head fills the circle."
        onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); grip.current = { x: e.clientX, y: e.clientY, from: place }; }}
        onPointerMove={move} onPointerUp={() => { grip.current = null; }} onPointerCancel={() => { grip.current = null; }}
        onWheel={(e) => zoomTo(place.zoom * (e.deltaY < 0 ? 1.08 : 1 / 1.08))}
        onKeyDown={(e) => {
          const step = { ArrowLeft: [-0.02, 0], ArrowRight: [0.02, 0], ArrowUp: [0, -0.02], ArrowDown: [0, 0.02] }[e.key];
          if (step) { e.preventDefault(); set({ ...place, x: place.x + step[0]!, y: place.y + step[1]! }); }
        }} />
      <svg viewBox="0 0 200 110" aria-hidden="true"><path d="M100 0 V58 M100 12 L68 42 M100 12 L132 42 M100 58 L80 106 M100 58 L120 106" /></svg>
      <label className="zoom">Zoom
        <input type="range" min={1} max={6} step={0.02} value={place.zoom} onChange={(e) => zoomTo(Number(e.target.value))} />
      </label>
    </div>
  );
}

function PictureDialog({ taken, first, onAdd, onClose }: { taken: string[]; first: File | null; onAdd: (p: NewPicture) => Promise<boolean>; onClose: () => void }) {
  const [image, setImage] = useState<ImageBitmap | null>(null);
  const [use, setUse] = useState<NewPicture["use"]>("head");
  const [name, setName] = useState("");
  const [place, setPlace] = useState<Place>({ zoom: 1, x: 0, y: 0 });
  const [problem, setProblem] = useState("");
  const preview = useRef<HTMLCanvasElement>(null);
  const used = taken.map((t) => t.toLowerCase());
  const suggestion = use === "head" ? (used.includes("me") ? "friend" : "me") : "picture";
  const final = (name.trim() || suggestion).slice(0, 24);

  const load = async (file: File | undefined) => {
    if (!file) return;
    try {
      setImage(await createImageBitmap(file, { imageOrientation: "from-image" }));
      setPlace({ zoom: 1, x: 0, y: 0 });
      setProblem("");
    } catch {
      setProblem("This file can't be opened as a picture. Use a JPG or PNG file.");
    }
  };
  useEffect(() => { if (first) void load(first); }, [first]);
  useEffect(() => {
    if (!image || use !== "picture" || !preview.current) return;
    const scale = Math.min(320 / image.width, 260 / image.height);
    preview.current.width = image.width * scale; preview.current.height = image.height * scale;
    preview.current.getContext("2d")!.drawImage(image, 0, 0, preview.current.width, preview.current.height);
  }, [image, use]);

  const add = async (e: FormEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!image) return;
    if (used.includes(final.toLowerCase())) { setProblem(`There is already a picture called ${final}. Choose another name.`); return; }
    if (await onAdd({ name: final, use, data: toPng(image, use, place) })) onClose();
  };

  return (
    <Dialog title="Add a picture" onClose={onClose}>
      <form onSubmit={add} onPaste={(e) => void load(e.clipboardData.files[0])}
        onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); void load(e.dataTransfer.files[0]); }}>
        {!image ? (
          <label className="drop">
            <input type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => void load(e.target.files?.[0])} />
            <strong>Choose a photo</strong>
            <span>or drop it here. It stays on this PC.</span>
          </label>
        ) : (
          <>
            <Segments label="Use it as" value={use} onChange={setUse} options={[{ id: "head", name: "Head of a stick figure" }, { id: "picture", name: "Whole picture" }]} />
            {use === "head"
              ? <><p>Drag and zoom until the head fills the circle.</p><HeadCropper image={image} place={place} onChange={setPlace} /></>
              : <canvas ref={preview} className="whole" role="img" aria-label="Your picture" />}
            <label className="naming">Name
              <input value={name} maxLength={24} placeholder={suggestion} onChange={(e) => { setName(e.target.value); setProblem(""); }} />
            </label>
            <p>Use this name in your idea, for example: {use === "head" ? `${final} waving and explaining gravity` : `show ${final} next to a bar chart`}.</p>
          </>
        )}
        {problem && <p role="alert" className="problem">{problem}</p>}
        {image && <footer><button type="button" onClick={() => setImage(null)}>Choose another photo</button><button type="submit" className="main">Add picture</button></footer>}
      </form>
    </Dialog>
  );
}

/** The added pictures as small chips. Their names are how the idea can mention them. */
export function PictureChips({ items, onRemove }: { items: { name: string; use: NewPicture["use"]; src: string }[]; onRemove?: (index: number) => void }) {
  if (!items.length) return null;
  return (
    <ul className="chips" aria-label="Pictures">
      {items.map((p, i) => (
        <li key={p.name}><img src={p.src} alt="" className={p.use} />{p.name}
          {onRemove && <button type="button" className="bare" aria-label={`Remove ${p.name}`} onClick={() => onRemove(i)}><Icon name="close" /></button>}</li>
      ))}
    </ul>
  );
}

/** "dropped" is a photo that was dropped on the message box or pasted into it. */
export function AddPicture({ taken, onAdd, disabled, dropped, onDone }: {
  taken: string[]; onAdd: (p: NewPicture) => Promise<boolean>; disabled?: boolean; dropped: File | null; onDone: () => void;
}) {
  const [open, setOpen] = useState(false);
  const usable = !disabled && taken.length < 6;
  useEffect(() => { if (dropped) { if (usable) setOpen(true); else onDone(); } }, [dropped]);
  const name = taken.length < 6 ? "Add a picture, for example your head for a stick figure" : "A video can have up to 6 pictures";
  return (
    <>
      <button type="button" className="round" aria-label={name} title={name} disabled={!usable} onClick={() => setOpen(true)}><Icon name="plus" /></button>
      {open && createPortal(<PictureDialog taken={taken} first={dropped} onAdd={onAdd} onClose={() => { setOpen(false); onDone(); }} />, document.body)}
    </>
  );
}
