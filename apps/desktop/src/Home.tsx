import { useRef, useState } from "react";
import { api, gigabytes, shortPath, type Defaults, type NewPicture, type NewVideo, type State } from "./api";
import { Composer } from "./Composer";
import { AddDocument, DocumentCard, type Attached } from "./Documents";
import { Icon } from "./icons";
import { Item, Menu } from "./Menu";
import { isReady, ModeMenu, realMode, type Run } from "./Models";
import { GetVoice, languagesOf, LENGTHS, LEVELS, Outline, OwnRatio, QUALITIES, ratioName, RATIOS, Segments, styleName, STYLES, Swatch, Switch, TONES, voiceName, withTone } from "./Options";
import { AddPicture, PictureChips } from "./Pictures";
import { Talk } from "./Talk";
import { Spark } from "./Sky";

/** Made with this app and its default model. Only the style was changed. */
const EXAMPLES = [
  { file: "wave", prompt: "Show how a sine wave is made from a point moving around a circle" },
  { file: "butterfly", prompt: "How does a caterpillar become a butterfly?" },
  { file: "pythagoras", prompt: "Explain the Pythagorean theorem with a right triangle and squares on each side" },
];

function Example({ file, prompt, onUse }: { file: string; prompt: string; onUse: () => void }) {
  const film = useRef<HTMLVideoElement>(null), [playing, setPlaying] = useState(false);
  const play = () => { const v = film.current!; v.currentTime = 0; v.play().catch(() => undefined); };
  const rest = () => { film.current!.pause(); setPlaying(false); };
  return (
    <button type="button" className="example" onClick={onUse} onPointerEnter={play} onPointerLeave={rest} onFocus={play} onBlur={rest}>
      <span className="screen" aria-hidden="true">
        <video ref={film} src={`/examples/${file}.mp4`} preload="none" muted loop playsInline tabIndex={-1} onPlaying={() => setPlaying(true)} />
        <img className="cover" src={`/examples/${file}.jpg`} alt="" data-on={!playing || undefined} />
      </span>
      <span>{prompt}</span>
    </button>
  );
}

/** The app comes without a model, because a model is far bigger than the app. This gets the first one. */
function FirstModel({ state, onMore }: { state: State; onMore: () => void }) {
  const { download } = state;
  const best = state.models.find((m) => m.recommended) ?? state.models[0]!;
  const loading = state.models.find((m) => m.id === download?.id);  // not the voices
  const [problem, setProblem] = useState("");
  const start = (id: string) => { setProblem(""); api.downloadModel(id).catch((e: Error) => setProblem(e.message)); };
  if (download && loading && !download.error) {
    const checking = download.done >= download.size;
    return (
      <section className="first" aria-label="First start">
        <h2>{checking ? "Checking the file" : "Downloading the AI"}</h2>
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
      <h2>First, download the AI</h2>
      <p>It makes your videos and runs on this PC. You download it once, and then the app works without internet.</p>
      <div className="line">
        <button type="button" className="main" onClick={() => start(best.id)}>
          {best.have ? `Continue the download, ${gigabytes(best.size - best.have)} left` : `Download, ${gigabytes(best.size)}`}
        </button>
        <button type="button" className="quiet" onClick={onMore}>More about the AI</button>
      </div>
      {(problem || download?.error) && <p className="problem" role="alert">{problem || download?.error}</p>}
    </section>
  );
}

const base64 = (f: File) => new Promise<string>((done, wrong) => { const r = new FileReader(); r.onload = () => done(String(r.result).split(",")[1] ?? ""); r.onerror = () => wrong(new Error("This file can't be opened.")); r.readAsDataURL(f); });

let picked: Partial<Defaults> = {};  // choices that were not sent yet survive as well
let file: Attached | null = null, draft = "";  // an unfinished idea survives a look at another project

export function Home({ state, run, onModels, onMake, onShowJob }: {
  state: State; run: Run; onModels: () => void; onMake: (video: NewVideo) => Promise<boolean>; onShowJob: () => void;
}) {
  const [prompt, setPrompt] = useState(draft);
  draft = prompt;
  const [pictures, setPictures] = useState<NewPicture[]>([]);
  const [dropped, setDropped] = useState<File | null>(null);
  const [document_, setDocument] = useState(file);
  file = document_;
  const read = (f: File) => void run(async () => {
    const isPdf = /\.pdf$/i.test(f.name);
    if (isPdf && f.size > 28_000_000) throw new Error("This PDF is larger than 28 MB. Use a smaller one, or paste the important part.");
    const given = isPdf ? { name: f.name, text: "", pdf: await base64(f) } : { name: f.name, text: f.size > 1_200_000 ? "x".repeat(400_000) : await f.text() };  // the engine says that it is too long
    const found = await api.lookInto(given);
    setDocument({ name: f.name, text: found.text, found });
  });
  const [own, setOwn] = useState(picked);  // only what differs from the settings
  picked = own;
  const now = { ...state.settings.defaults, ...own };
  const set = (changes: Partial<Defaults>) => setOwn({ ...own, ...changes });
  const ready = isReady(state), line = state.waiting.length + (state.job ? 1 : 0);
  const { voice } = state;

  return (
    <main className="home">
      <div className="column">
        <Spark letters={prompt.length} />
        <h1>What should your video explain?</h1>
        {!ready && <FirstModel state={state} onMore={onModels} />}
        <div className="tone">
          <Segments label="How it is told" value={now.tone} options={TONES} onChange={(tone) => set(withTone(tone, now.style))} />
          <Menu name="Who is it for?" label={`For ${(LEVELS.find((l) => l.id === now.whom)?.name ?? "Everyone").toLowerCase()}`}>
            {LEVELS.map((l) => <Item key={l.id} checked={now.whom === l.id} hint={l.about} onChoose={() => set({ whom: l.id })}>{l.name}</Item>)}
          </Menu>
          <p key={now.tone}>{TONES.find((t) => t.id === now.tone)?.about}</p>
        </div>
        <Composer value={prompt} onChange={setPrompt} label="Your idea" placeholder={document_ ? "What should the video show? Choose above, or write it" : "Describe one idea in your own words"} most={600} focus={ready} onPhoto={setDropped} onDocument={read}
          ready={ready && (prompt.trim().length > 3 || !!document_)}
          onSend={async () => { if (await onMake({ prompt, name: "", pictures, shape: now.shape, seconds: now.seconds, quality: now.quality, style: now.style, voice: now.voice, check_plan: now.check_plan, mode: realMode(state, now.mode), tone: now.tone, whom: now.whom, document: document_ ? { name: document_.name, text: document_.text } : undefined })) { draft = ""; file = null; picked = {}; if (Object.keys(own).length) void api.setDefaults(own).catch(() => undefined); } }}  // the next video begins with the same choices
          above={<>
            <PictureChips items={pictures.map((p) => ({ ...p, src: p.data }))} onRemove={(i) => setPictures(pictures.filter((_, j) => j !== i))} />
            {document_ && <DocumentCard item={document_} chosen={prompt} onIdea={setPrompt} onRemove={() => { setDocument(null); if (document_.found.ideas.some((i) => i.text === prompt)) setPrompt(""); }} />}
          </>}
          tools={
            <>
              <AddPicture taken={pictures.map((p) => p.name)} dropped={dropped} onDone={() => setDropped(null)} onAdd={async (p) => { setPictures([...pictures, p]); return true; }} />
              <AddDocument onFile={read} />
              <Menu name="Video ratio" arrow={false} icon={<Outline shape={now.shape} />} label={ratioName(now.shape)}>
                {RATIOS.map((r) => <Item key={r.shape} checked={now.shape === r.shape} icon={<Outline shape={r.shape} />} hint={r.use} onChoose={() => set({ shape: r.shape })}>{r.name} {r.shape}</Item>)}
                <OwnRatio value={now.shape} onChange={(shape) => set({ shape })} />
              </Menu>
              <Menu name={`Style: ${styleName(now.style)}`} arrow={false} icon={<Swatch style={now.style} />}>
                {STYLES.map((s) => <Item key={s.id} checked={now.style === s.id} icon={<Swatch style={s.id} />} onChoose={() => set({ style: s.id })}>{s.name}</Item>)}
              </Menu>
              <Menu name="Voice" arrow={false} icon={<Icon name="voice" />} label={voiceName(state, now.voice)} panel={!voice.installed}>
                {voice.installed ? (
                  <>
                    <Item checked={!now.voice} hint="Only text on the screen" onChoose={() => set({ voice: "" })}>No voice</Item>
                    {languagesOf(state).map((language) => (
                      <div key={language} role="group" aria-label={language}><p className="group">{language}</p>
                        {voice.voices.filter((v) => v.language === language).map((v) => <Item key={v.id} checked={now.voice === v.id} onChoose={() => set({ voice: v.id })}>{v.name}</Item>)}</div>
                    ))}
                  </>
                ) : <><h3>Let your videos speak</h3><p>A voice reads the captions aloud, without internet.</p><GetVoice state={state} /></>}
              </Menu>
              <Menu name="Length" arrow={false} icon={<Icon name="clock" />} label={`${now.seconds} s`}>
                {LENGTHS.map((s) => <Item key={s} checked={now.seconds === s} onChoose={() => set({ seconds: s })}>{s} seconds</Item>)}
              </Menu>
              <Menu name="More options" icon={<Icon name="sliders" />} className="round" arrow={false} panel>
                <div className="row"><div><h3>Storyboard first</h3><p>Check the steps before the video is made.</p></div>
                  <Switch label="Show me the storyboard first" on={now.check_plan} onChange={(check_plan) => set({ check_plan })} /></div>
                <div className="row"><h3>Quality</h3><Segments label="Quality" value={now.quality} options={QUALITIES} onChange={(quality) => set({ quality })} /></div>
                <div className="row"><div><h3>Saved in</h3><p title={state.settings.place}>{shortPath(state.settings.place)}</p></div>
                  <button type="button" onClick={() => void run(api.choosePlace)}>Change</button></div>
              </Menu>
              <span className="space" />
              <ModeMenu state={state} mode={now.mode} onChange={(mode) => set({ mode })} onMore={onModels} />
              <Talk state={state} text={prompt} onText={(all) => setPrompt(all.slice(0, 600))} />
            </>
          } />
        {line > 0 && <p className="under">{line === 1 ? "One video is being made." : `${line} videos are in the line.`} A new idea starts after {line === 1 ? "it" : "them"}. <button type="button" className="link" onClick={onShowJob}>Show the video</button></p>}
        <section className="examples" aria-label="Examples made with this app">
          {EXAMPLES.map((e) => <Example key={e.file} {...e} onUse={() => { setPrompt(e.prompt); document.querySelector<HTMLElement>(".composer textarea")?.focus(); }} />)}
        </section>
      </div>
    </main>
  );
}
