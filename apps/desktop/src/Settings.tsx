import { useState, type ReactNode } from "react";
import { version } from "../package.json";
import { api, shortPath, type Defaults, type State } from "./api";
import { Dialog } from "./Dialog";
import { Icon, Wave, type IconName } from "./icons";
import { ModelList, StepList, type Run } from "./Models";
import { GetListen } from "./Talk";
import { LENGTHS, QUALITIES, RatioTiles, Segments, StyleTiles, Switch, TONES, VoiceSelect, withTone } from "./Options";

export type Tab = "general" | "videos" | "model" | "about";
const TABS: { id: Tab; name: string; icon: IconName }[] = [
  { id: "general", name: "General", icon: "settings" }, { id: "videos", name: "New videos", icon: "video" },
  { id: "model", name: "AI", icon: "chip" }, { id: "about", name: "About", icon: "info" },
];

/** Words on the left, the control on the right. "below" puts a wide control under the words. */
function Row({ title, text, children, below = false }: { title: string; text?: ReactNode; children: ReactNode; below?: boolean }) {
  return <div className={below ? "row below" : "row"}><div><h3>{title}</h3>{text && <p>{text}</p>}</div><div className="control">{children}</div></div>;
}

export function Settings({ state, run, start, onOpen, onClose }: { state: State; run: Run; start: Tab; onOpen: () => void; onClose: () => void }) {
  const [tab, setTab] = useState<Tab>(start);
  const now = state.settings.defaults;
  const set = (changes: Partial<Defaults>) => void run(() => api.setDefaults(changes));
  return (
    <Dialog title="Settings" className="settings" onClose={onClose}>
      <div className="split">
        <div className="tabs" role="tablist" aria-label="Settings" aria-orientation="vertical"
          onKeyDown={(e) => {
            const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
            if (!step) return;
            const next = TABS[(TABS.findIndex((t) => t.id === tab) + step + TABS.length) % TABS.length]!;
            setTab(next.id);
            document.getElementById(`tab-${next.id}`)?.focus();
          }}>
          {TABS.map((t) => (
            <button key={t.id} id={`tab-${t.id}`} type="button" role="tab" aria-selected={tab === t.id} tabIndex={tab === t.id ? 0 : -1} onClick={() => setTab(t.id)}><Icon name={t.icon} />{t.name}</button>
          ))}
        </div>
        <div className="page" role="tabpanel" aria-labelledby={`tab-${tab}`} key={tab}>
          {tab === "general" && (
            <>
              <Row title="Appearance" text="System follows the setting of Windows.">
                <Segments label="Appearance" value={now.theme} onChange={(theme) => set({ theme })} options={[{ id: "system", name: "System" }, { id: "light", name: "Light" }, { id: "dark", name: "Dark" }]} />
              </Row>
              <Row title="Project folder" text={<span title={state.settings.place}>New projects are saved in <strong>{shortPath(state.settings.place)}</strong></span>}>
                <button type="button" onClick={() => void run(api.choosePlace)}>Change</button>
              </Row>
              <Row title="Open a project" text="Adds a project from another folder, for example after you moved it.">
                <button type="button" onClick={onOpen}>Choose folder</button>
              </Row>
            </>
          )}
          {tab === "videos" && (
            <>
              <p className="intro">New videos start with these choices. What you pick in the message box is remembered here for the next one.</p>
              <Row title="How it is told" text={TONES.find((t) => t.id === now.tone)?.about}>
                <Segments label="How it is told" value={now.tone} options={TONES} onChange={(tone) => set(withTone(tone, now.style))} /></Row>
              <Row title="Ratio" below><RatioTiles value={now.shape} onChange={(shape) => set({ shape })} /></Row>
              <Row title="Style" below><StyleTiles value={now.style} onChange={(style) => set({ style })} /></Row>
              <Row title="Length" text="About this long, in seconds.">
                <Segments label="Length" value={now.seconds} onChange={(seconds) => set({ seconds })} options={LENGTHS.map((s) => ({ id: s, name: s }))} />
              </Row>
              <Row title="Quality" text="Higher quality takes longer to draw.">
                <Segments label="Quality" value={now.quality} onChange={(quality) => set({ quality })} options={QUALITIES} />
              </Row>
              <Row title="Way of working" text="Best of two plans two videos and keeps the better one, in about twice the time. Thorough plans one and checks every picture. In Free, the AI writes the whole animation itself, which is more surprising and fails more often. Fast makes more mistakes.">
                <Segments label="Way of working" value={now.mode} onChange={(mode) => set({ mode })} options={[{ id: "best", name: "Best of two" }, { id: "thorough", name: "Thorough" }, { id: "free", name: "Free" }, { id: "fast", name: "Fast" }]} />
              </Row>
              <Row title="Voice" text={state.voice.installed ? "Reads the captions aloud." : "Reads the captions aloud, without internet."}><VoiceSelect state={state} value={now.voice} onChange={(voice) => set({ voice })} /></Row>
              <Row title="Voice input" text={state.listen.installed ? "Click the microphone in the message box and speak. What you say stays on your PC." : "Speak your idea instead of typing it, without internet."}>
                {state.listen.installed ? <select aria-label="Language you speak" value={now.speaks} onChange={(e) => set({ speaks: e.target.value })}>{state.listen.languages.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select> : <GetListen state={state} />}
              </Row>
              <Row title="Sound effects" text="Quiet sounds that fit the scene, such as rain, an engine or a chime.">
                <Switch label="Sound effects" on={now.sounds} onChange={(sounds) => set({ sounds })} />
              </Row>
              <Row title="Ask when something is unclear" text="Up to three quick questions before the work starts. Otherwise the AI decides.">
                <Switch label="Ask when something is unclear" on={now.ask} onChange={(ask) => set({ ask })} />
              </Row>
              <Row title="Learn from my opinion" text={state.learned.liked + state.learned.wrong ? `So far: ${state.learned.liked} liked ${state.learned.liked === 1 ? "video" : "videos"} and ${state.learned.wrong} wrong ${state.learned.wrong === 1 ? "picture" : "pictures"}. This stays on your PC.` : "Use the thumbs under a video. New videos then follow what you liked. This stays on your PC."}>
                {state.learned.liked + state.learned.wrong > 0 && <button type="button" className="quiet" onClick={() => void run(api.forgetLessons)}>Forget it all</button>}
                <Switch label="Learn from my opinion" on={now.learn} onChange={(learn) => set({ learn })} />
              </Row>
              <Row title="Show the storyboard first" text="You can change the steps before the video is made.">
                <Switch label="Show the storyboard first" on={now.check_plan} onChange={(check_plan) => set({ check_plan })} />
              </Row>
            </>
          )}
          {tab === "model" && <><p className="intro">The AI runs on this PC, so nothing you type leaves it. A video is made in steps, and each step can have its own model. One model can do them all, so you never need more than the first one.</p><StepList state={state} run={run} /><ModelList state={state} run={run} /></>}
          {tab === "about" && (
            <div className="about">
              <Wave />
              <h3>Manim-Claw {version}</h3>
              <p>Free and open source, under the GPL-3.0 licence. No account and no tracking. The app only goes online to download the AI or the voices.</p>
              <p>Animations are drawn with Manim Community. This app is a separate project and is not run by the Manim community.</p>
              <div>
                <button type="button" className="link" onClick={() => void run(() => api.openPage("source"))}>Source code<Icon name="outside" /></button>
                <button type="button" className="link" onClick={() => void run(() => api.openPage("licences"))}>Licences of everything used<Icon name="outside" /></button>
              </div>
            </div>
          )}
        </div>
      </div>
    </Dialog>
  );
}
