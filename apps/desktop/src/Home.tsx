import { useState, type FormEvent } from "react";
import { api, gigabytes, shortPath, type NewPicture, type NewVideo, type State } from "./api";
import { StylePicker, VoicePicker } from "./Look";
import { Pictures } from "./Pictures";
import { RatioPicker } from "./RatioPicker";

const IDEAS = [
  "Show how a wave is made by a point moving around a circle",
  "Why are sunsets red?",
  "Bar chart of my sales: March 12, April 18, May 31",
  "Explain fractions to a seven-year-old",
];
const LENGTHS = [10, 20, 30, 60];
const QUALITIES = [["480p", "Low"], ["720p", "Medium"], ["1080p", "High"]] as const;

/** The app comes without a model, because a model is far bigger than the app. This gets the first one. */
function FirstModel({ state, onModel }: { state: State; onModel: () => void }) {
  const { download } = state;
  const best = state.models.find((m) => m.recommended) ?? state.models[0]!;
  const loading = state.models.find((m) => m.id === download?.id);  // not the voice
  const [problem, setProblem] = useState("");
  const start = (id: string) => { setProblem(""); api.downloadModel(id).catch((e: Error) => setProblem(e.message)); };
  if (download && loading && !download.error) {
    const checking = download.done >= download.size;
    return (
      <section className="first" aria-label="First start">
        <h2>{checking ? "Checking the file" : `Downloading ${loading.name}`}</h2>
        <div className="download">
          <progress max={download.size} value={checking ? undefined : download.done} aria-label={`Downloading ${loading.name}`} />
          <span>{gigabytes(download.done)} of {gigabytes(download.size)}</span>
          <button type="button" onClick={() => void api.stopDownload()}>Stop</button>
        </div>
        <p>You can already write your idea below. If you close the app, the download continues where it stopped.</p>
      </section>
    );
  }
  return (
    <section className="first" aria-label="First start">
      <h2>First, get the AI model</h2>
      <p>It writes your animations and runs on this PC. You download it once, and then the app works without internet.</p>
      <div className="go">
        <button type="button" className="main" onClick={() => start(best.id)}>
          {best.have ? `Continue the download, ${gigabytes(best.size - best.have)} left` : `Download ${best.name}, ${gigabytes(best.size)}`}
        </button>
        <button type="button" className="plain" onClick={onModel}>Other models</button>
      </div>
      {(problem || download?.error) && <p className="problem" role="alert">{problem || download?.error}</p>}
    </section>
  );
}

export function Home({ state, busy, ready, modelName, place, onModel, onPlace, onMake }: {
  state: State; busy: boolean; ready: boolean; modelName: string; place: string;
  onModel: () => void; onPlace: () => void; onMake: (video: NewVideo) => void;
}) {
  const [prompt, setPrompt] = useState("");
  const [name, setName] = useState("");
  const [shape, setShape] = useState("16:9");
  const [seconds, setSeconds] = useState(20);
  const [quality, setQuality] = useState("720p");
  const [pictures, setPictures] = useState<NewPicture[]>([]);
  const [style, setStyle] = useState("night");
  const [voice, setVoice] = useState("");
  const [checkPlan, setCheckPlan] = useState(false);
  const submit = (e: FormEvent) => { e.preventDefault(); if (prompt.trim() && !busy && ready) onMake({ prompt, name, shape, seconds, quality, pictures, style, voice, check_plan: checkPlan }); };

  return (
    <main className="home">
      {!ready && <FirstModel state={state} onModel={onModel} />}
      <form onSubmit={submit}>
        <h1><label htmlFor="prompt">What should your video explain?</label></h1>
        <textarea id="prompt" autoFocus={ready} rows={2} maxLength={600} value={prompt} onChange={(e) => setPrompt(e.target.value)}
          placeholder="Describe one idea in your own words"
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) submit(e); }} />
        <ul className="ideas" aria-label="Ideas to try">
          {IDEAS.map((idea) => <li key={idea}><button type="button" onClick={() => setPrompt(idea)}>{idea}</button></li>)}
        </ul>
        <Pictures items={pictures.map((p) => ({ ...p, src: p.data }))} onRemove={(i) => setPictures(pictures.filter((_, j) => j !== i))}
          onAdd={async (p) => { setPictures([...pictures, p]); return true; }} />
        <RatioPicker value={shape} onChange={setShape} />
        <StylePicker value={style} onChange={setStyle} />
        <div className="pair">
          <VoicePicker state={state} value={voice} onChange={setVoice} />
          <label className="check"><input type="checkbox" checked={checkPlan} onChange={(e) => setCheckPlan(e.target.checked)} />
            <span>Show me the storyboard first <small>You can change it before the video is made.</small></span></label>
        </div>
        <div className="go">
          <button type="submit" className="main" disabled={!ready || busy || !prompt.trim()}>Make video</button>
          {ready ? <button type="button" className="plain" onClick={onModel}>Model: {modelName}</button> : <span>Ready as soon as the model is downloaded.</span>}
        </div>
        <details className="more">
          <summary>More options <small>{seconds} seconds, {QUALITIES.find(([q]) => q === quality)?.[1].toLowerCase()} quality, saved in {shortPath(place)}</small></summary>
          <div className="pair">
            <fieldset>
              <legend>Length in seconds</legend>
              <div className="options">
                {LENGTHS.map((s) => <button key={s} type="button" aria-pressed={seconds === s} onClick={() => setSeconds(s)}>{s}</button>)}
              </div>
            </fieldset>
            <fieldset>
              <legend>Quality</legend>
              <div className="options">
                {QUALITIES.map(([q, label]) => (
                  <button key={q} type="button" aria-pressed={quality === q} onClick={() => setQuality(q)}><span>{label} <small>{q}</small></span></button>
                ))}
              </div>
            </fieldset>
          </div>
          <div className="pair">
            <div>
              <label htmlFor="name">Project name</label>
              <input id="name" value={name} maxLength={60} onChange={(e) => setName(e.target.value)} placeholder="Same as your idea" />
            </div>
            <div>
              <span className="label" id="place-label">Project folder</span>
              <div className="line">
                <span className="place" title={place}>{shortPath(place)}</span>
                <button type="button" onClick={onPlace} aria-describedby="place-label">Change</button>
              </div>
            </div>
          </div>
        </details>
        {busy && <p>Another video is being made right now. You can start this one when it is done.</p>}
      </form>
    </main>
  );
}
