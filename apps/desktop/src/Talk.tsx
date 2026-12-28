import { useEffect, useRef, useState } from "react";
import { api, clock, type State } from "./api";
import { Icon } from "./icons";
import { Menu } from "./Menu";
import { Spark } from "./Sky";

const LONGEST = 28;  // seconds. Whisper hears 30 at once, and loses words where two parts meet. Another click adds more
const megabytes = (bytes: number) => `${Math.round(bytes / 1e6)} MB`;
const base64 = (sound: Blob) => new Promise<string>((done, wrong) => { const r = new FileReader(); r.onload = () => done(String(r.result).split(",")[1] ?? ""); r.onerror = () => wrong(new Error("The recording can't be read.")); r.readAsDataURL(sound); });

/** Whisper is a separate download, offered the first time somebody wants to speak. */
export function GetListen({ state }: { state: State }) {
  const { listen, download } = state, [problem, setProblem] = useState("");
  if (download?.id === "listen" && !download.error) {
    return (
      <div className="download">
        <progress max={download.size} value={download.done} aria-label="Downloading voice input" />
        <span>{megabytes(download.done)} of {megabytes(download.size)}</span>
        <button type="button" onClick={() => void api.stopDownload()}>Stop</button>
      </div>
    );
  }
  const wrong = problem || (download?.id === "listen" && download.error);
  return (
    <div className="get">
      <button type="button" onClick={() => { setProblem(""); api.downloadListen().catch((e: Error) => setProblem(e.message)); }}>Get voice input, {megabytes(listen.size)}</button>
      {wrong && <p className="problem" role="alert">{wrong}</p>}
    </div>
  );
}

/** The microphone in the message box. One click starts, the next one ends. The words appear while one speaks, and can still be changed afterwards. */
export function Talk({ state, text, onText }: { state: State; text: string; onText: (all: string) => void }) {
  const [now, setNow] = useState<"rest" | "asks" | "hears" | "reads">("rest"), [seconds, setSeconds] = useState(0), [problem, setProblem] = useState("");
  const recorder = useRef<MediaRecorder | null>(null), gone = useRef(false);
  const before = useRef(""), tell = useRef(onText);  // what stood there already, and the newest way to change it
  tell.current = onText;
  const write = (said: string) => tell.current(`${before.current} ${said}`.trim());
  const release = () => recorder.current?.stream.getTracks().forEach((t) => t.stop());  // the light of the microphone goes off
  useEffect(() => { gone.current = false; return () => { gone.current = true; release(); }; }, []);
  useEffect(() => {
    if (now !== "hears") return;
    const timer = window.setInterval(() => setSeconds((s) => { if (s + 1 >= LONGEST) recorder.current?.stop(); return s + 1; }), 1000);
    return () => clearInterval(timer);
  }, [now]);
  useEffect(() => { if (!problem) return; const timer = window.setTimeout(() => setProblem(""), 7000); return () => clearTimeout(timer); }, [problem]);

  const start = async () => {
    setProblem(""); setNow("asks"); before.current = text.trim();
    void api.beginListening().catch(() => undefined);  // it loads while people take a breath
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, noiseSuppression: true, echoCancellation: true } });
      if (gone.current) { stream.getTracks().forEach((t) => t.stop()); return; }
      const parts: Blob[] = [], r = recorder.current = new MediaRecorder(stream, { audioBitsPerSecond: 48000 });
      let busy = false, ended = false, sent = 0;
      const soFar = async () => {  // one pass after the other, always over everything that was said, so earlier words get better too
        if (busy || ended || parts.length < 2 || parts.length === sent) return;
        busy = true; sent = parts.length;
        try { const { text: said } = await api.listen(await base64(new Blob(parts, { type: r.mimeType })), true); if (!ended && !gone.current && said) write(said); }
        catch { /* the pass at the end counts */ }
        busy = false;
        void soFar();
      };
      r.ondataavailable = (e) => { if (e.data.size) { parts.push(e.data); void soFar(); } };
      r.onstop = async () => {
        ended = true;
        release();
        if (gone.current) return;
        setNow("reads");
        try { const { text: said } = await api.listen(await base64(new Blob(parts, { type: r.mimeType }))); if (!gone.current) write(said); }
        catch (e) { setProblem((e as Error).message); }
        setNow("rest");
        document.querySelector<HTMLElement>(".composer textarea")?.focus();
      };
      setSeconds(0); r.start(400); setNow("hears");
    } catch (e) {
      const name = (e as DOMException).name;
      setProblem(name === "NotAllowedError" ? "The microphone is not allowed. Click the lock or microphone at the top of the window, or look in the Windows settings under Privacy, Microphone."
        : name === "NotFoundError" ? "No microphone was found. Connect one and try again." : "The microphone can't be used right now. Another program may have it.");
      setNow("rest");
    }
  };

  if (!state.listen.installed) {
    return <Menu name="Speak your idea" arrow={false} icon={<Icon name="mic" />} className="round" panel><h3>Speak instead of typing</h3><p>Your words become text on this PC, without internet. No recording is kept.</p><GetListen state={state} /></Menu>;
  }
  const label = now === "hears" ? "Stop and write it down" : now === "reads" ? "Writing down what you said" : "Speak your idea";
  return (
    <>
      {problem && <span className="hidden" role="alert">{problem}</span>}
      {problem && <span className="toast said" aria-hidden="true">{problem}</span>}
      <button type="button" className={now === "hears" ? "round talk on" : "round talk"} aria-label={label} title={label} aria-pressed={now === "hears"} disabled={now === "asks" || now === "reads"}
        onClick={() => (now === "hears" ? recorder.current?.stop() : void start())}>
        {now === "hears" ? clock(seconds) : now === "reads" ? <Spark works /> : <Icon name="mic" />}
      </button>
    </>
  );
}
