import { useLayoutEffect, useRef, useState, type RefObject } from "react";
import { api, clock, pictureUrl, posterUrl, videoUrl, type Job, type Project, type State, type Version } from "./api";
import { Composer, PRIVATE } from "./Composer";
import { Icon } from "./icons";
import { Item, Menu } from "./Menu";
import type { Run } from "./Models";
import { AddPicture, PictureChips } from "./Pictures";
import { Spark, Trail } from "./Sky";
import { Talk } from "./Talk";
import { LookDialog, SaveDialog, WordsDialog } from "./VideoDialogs";

const sides = (shape: string): [number, number] => { const [w = 16, h = 9] = shape.split(":").map(Number); return [w, h]; };

/** How long it still takes, from the time this PC usually needs. Nobody knows exactly, so it is said roughly. */
const timeLeft = (left: number) => (left > 75 ? `About ${Math.round(left / 60)} minutes left` : left > 40 ? "About a minute left" : left > 0 ? "Less than a minute left" : "This one takes a little longer");

/** The place where the video will be, in its shape. A star turns while the AI thinks. The steps take the place of the shimmering lines as the model writes them. */
function Working({ job, version, usual }: { job: Job; version: Version; usual: number | null }) {
  const [w, h] = sides(version.shape), roomy = w / h >= 0.75;  // a tall frame is too narrow for sentences, so they go next to it
  const steps = job.plan.length > 0 && <ol className="steps" aria-label="Storyboard">{job.plan.map((line, i) => <li key={i} style={{ "--i": i } as React.CSSProperties}>{line}</li>)}</ol>;
  return (
    <div className="making">
      <div className="film frame" style={{ aspectRatio: `${w} / ${h}`, "--shape": w / h } as React.CSSProperties}>
        <div className="middle">{(roomy && steps) || <div className="hush" aria-hidden="true"><Spark works />{roomy && <><b /><b /><b /></>}</div>}</div>
        <div className="foot">
          <p className="status" role="status"><span className="now" key={job.stage}>{roomy && steps && <Spark works />}{job.stage}</span><span className="left" aria-hidden="true">{usual === null ? clock(job.elapsed) : timeLeft(usual - job.elapsed)}</span></p>
          <Trail part={usual === null ? null : Math.min(0.96, job.elapsed / usual)} />
        </div>
      </div>
      {!roomy && steps}
    </div>
  );
}

/** The AI is not sure what is meant. One click on an answer is enough, and own words are always possible. */
function Questions({ project, version, busy, run }: { project: Project; version: Version; busy: boolean; run: Run }) {
  const asked = version.questions ?? [];
  const [answers, setAnswers] = useState<string[]>(asked.map(() => ""));
  const set = (i: number, text: string) => setAnswers(answers.map((old, j) => (j === i ? text : old)));
  return (
    <form className="ask" onSubmit={(e) => { e.preventDefault(); void run(() => api.answer(project.id, version.id, answers)); }}>
      <p>{asked.length > 1 ? "Before I start, I want to be sure that I understand you." : "Before I start, one question."}</p>
      {asked.map((q, i) => (
        <fieldset key={i}>
          <legend>{q.question}</legend>
          <div className="line">
            {q.answers.map((a) => <button key={a} type="button" aria-pressed={answers[i] === a} onClick={() => set(i, answers[i] === a ? "" : a)}>{a}</button>)}
          </div>
          <input {...PRIVATE} aria-label={`Your own answer: ${q.question}`} placeholder="Or write it in your own words" maxLength={300} value={q.answers.includes(answers[i]!) ? "" : answers[i]} onChange={(e) => set(i, e.target.value)} />
        </fieldset>
      ))}
      <div className="line">
        <button type="submit" className="main" disabled={busy || answers.some((a) => !a.trim())}>Make the video</button>
        <button type="button" className="quiet" disabled={busy} onClick={() => void run(() => api.answer(project.id, version.id, []))}>Decide for me</button>
      </div>
    </form>
  );
}

/** The plan the model suggests. Nothing is drawn until the person is happy with it. */
function PlanEditor({ project, version, busy, run }: { project: Project; version: Version; busy: boolean; run: Run }) {
  const [lines, setLines] = useState(version.plan);
  return (
    <form className="plan" onSubmit={(e) => { e.preventDefault(); void run(() => api.usePlan(project.id, version.id, lines)); }}>
      <p>Is this the video you want? You can change the steps first.</p>
      <ol>
        {lines.map((line, i) => (
          <li key={i}>
            <textarea {...PRIVATE} aria-label={`Step ${i + 1}`} rows={line.length > 75 ? 2 : 1} maxLength={160} value={line} onChange={(e) => setLines(lines.map((old, j) => (j === i ? e.target.value : old)))} />
            <button type="button" className="bare" aria-label={`Remove step ${i + 1}`} title="Remove step" disabled={lines.length < 2} onClick={() => setLines(lines.filter((_, j) => j !== i))}><Icon name="close" /></button>
          </li>
        ))}
      </ol>
      <div className="line">
        <button type="submit" className="main" disabled={busy || !lines.some((l) => l.trim())}>Make the video</button>
        {lines.length < 6 && <button type="button" onClick={() => setLines([...lines, ""])}><Icon name="plus" />Add a step</button>}
      </div>
    </form>
  );
}

/** The video. First its picture fades in, and when it starts, the picture melts into the film. Nothing is ever black or empty. */
function Film({ project, version, latest, fresh, player }: { project: Project; version: Version; latest: boolean; fresh: boolean; player: RefObject<HTMLVideoElement | null> }) {
  const [w, h] = sides(version.shape), still = version.poster ? posterUrl(project.id, version.id) : undefined;
  const [ready, setReady] = useState(!still), [cover, setCover] = useState(false), [late, setLate] = useState(false);
  const [near, setNear] = useState(false), [resting, setResting] = useState(!fresh);  // the controls would cover the caption, so they only come with the pointer or the keyboard
  const timer = useRef(0);
  const wait = (on: boolean) => { clearTimeout(timer.current); if (on) timer.current = window.setTimeout(() => setLate(true), 300); else setLate(false); };
  return (
    <div className={latest ? "player film" : "player"} data-ready={ready || undefined} style={{ aspectRatio: `${w} / ${h}`, "--shape": w / h } as React.CSSProperties}
      onPointerEnter={() => { setNear(true); if (player.current) player.current.preload = "auto"; }} onPointerLeave={() => setNear(false)} onFocus={() => setNear(true)} onBlur={() => setNear(false)}>
      <video ref={player} src={videoUrl(project.id, version.id) + (still || fresh ? "" : "#t=3")} poster={still} controls={near} tabIndex={0} playsInline preload="metadata" autoPlay={fresh} loop={!version.voice && !version.sounds} muted={!version.voice && !version.sounds}
        onPlay={(e) => { setResting(false); if (still && e.currentTarget.currentTime < 0.05) setCover(true); }} onPlaying={() => { setCover(false); wait(false); }} onPause={() => { setCover(false); wait(false); setResting(true); }} onWaiting={() => wait(true)} />
      {still && <img className="cover" src={still} alt="" data-on={cover || undefined} onLoad={() => setReady(true)} onError={() => setReady(true)} />}
      {resting && !near && <span className="play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5.500v13l11-6.500z" /></svg></span>}
      {late && <Spark works label="Loading" />}
    </div>
  );
}

const REASONS = [{ id: "facts", name: "Something isn't true" }, { id: "unclear", name: "Hard to follow" }, { id: "dull", name: "Boring to look at" }, { id: "other", name: "Not what I asked for" }];

/** What was wrong. One click is enough, and the next version gets better by it. */
function WhatWasWrong({ project, version, busy, run, onClose }: { project: Project; version: Version; busy: boolean; run: Run; onClose: () => void }) {
  const old = version.feedback, drawn = version.drawn ?? [];
  const [wrong, setWrong] = useState(old?.wrong ?? []), [reasons, setReasons] = useState(old?.reasons ?? []), [text, setText] = useState(old?.text ?? "");
  const flip = (list: string[], id: string) => (list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  const said = wrong.length + reasons.length > 0 || text.trim().length > 2;
  const send = async (again: boolean) => {
    if (await run(() => api.judge(project.id, version.id, { good: false, wrong, reasons, text })) && (!again || await run(() => api.add(project.id, { kind: "retry" })))) onClose();
  };
  return (
    <form className="ask" onSubmit={(e) => { e.preventDefault(); void send(true); }}>
      {drawn.length > 0 && <fieldset><legend>Is a picture wrong?</legend><div className="line">
        {drawn.map((name) => <button key={name} type="button" aria-pressed={wrong.includes(name)} onClick={() => setWrong(flip(wrong, name))}>{name}</button>)}
      </div></fieldset>}
      <fieldset><legend>{drawn.length > 0 ? "Or something else?" : "What was wrong?"}</legend><div className="line">
        {REASONS.map((r) => <button key={r.id} type="button" aria-pressed={reasons.includes(r.id)} onClick={() => setReasons(flip(reasons, r.id))}>{r.name}</button>)}
      </div>
        <input {...PRIVATE} aria-label="What should be better" placeholder="Say what should be better, if you like" maxLength={200} value={text} onChange={(e) => setText(e.target.value)} />
      </fieldset>
      <div className="line">
        <button type="submit" className="main" disabled={busy || !said}>Make a better one</button>
        <button type="button" className="quiet" disabled={busy || !said} onClick={() => void send(false)}>Only remember it</button>
      </div>
    </form>
  );
}

function Finished({ project, version, latest, fresh, busy, state, run, onBase }: {
  project: Project; version: Version; latest: boolean; fresh: boolean; busy: boolean; state: State; run: Run; onBase: () => void;
}) {
  const [open, setOpen] = useState<"words" | "look" | "save" | null>(null);
  const [saved, setSaved] = useState<{ name: string; about: string } | null>(null);  // a file next to the video
  const [asking, setAsking] = useState(false);
  const opinion = version.feedback, judge = (good: boolean | undefined) => void run(() => api.judge(project.id, version.id, { good }));
  const player = useRef<HTMLVideoElement>(null);
  const moments = (version.said ?? []).filter((s) => s.start !== undefined && s.kind !== "title");
  const dialog = { project, version, run, onClose: () => setOpen(null) };
  const jump = (start: number) => { const v = player.current; if (v) { v.currentTime = start; void v.play(); v.scrollIntoView({ block: "nearest", behavior: "smooth" }); } };
  return (
    <>
      <Film project={project} version={version} latest={latest} fresh={fresh} player={player} />
      {version.message && <p className="fact">{version.message}</p>}
      {!!version.did?.length && <p className="fact"><strong>What I changed:</strong> {version.did.join(", ")}.</p>}
      <div className="actions">
        <button type="button" onClick={() => run(() => api.showOutput(project.id))}><Icon name="folder" />Show in folder</button>
        <button type="button" disabled={busy || !version.texts.length} onClick={() => setOpen("words")}><Icon name="text" />Edit words</button>
        <button type="button" disabled={busy} onClick={() => setOpen("look")}><Icon name="sliders" />Change look</button>
        {latest && <button type="button" disabled={busy} onClick={() => run(() => api.add(project.id, { kind: "retry" }))}><Icon name="again" />Try again</button>}
        <button type="button" className="bare" aria-label="Good video" title="Good video" aria-pressed={opinion?.good === true} disabled={busy} onClick={() => { setAsking(false); judge(opinion?.good ? undefined : true); }}><Icon name="good" /></button>
        <button type="button" className="bare" aria-label="Not good" title="Not good" aria-pressed={opinion?.good === false} aria-expanded={asking} disabled={busy} onClick={() => setAsking(!asking)}><Icon name="bad" /></button>
        <Menu name="More" icon={<Icon name="dots" />} className="bare" arrow={false}>
          {!latest && <Item icon={<Icon name="pen" />} disabled={busy} onChoose={onBase}>Ask for a change to this one</Item>}
          <Item icon={<Icon name="again" />} hint={version.tone === "fun" ? "Clear steps, with names on everything" : "A cartoon with characters and jokes"} disabled={busy} onChoose={() => void run(() => api.add(project.id, { kind: "change", base: version.id, text: version.tone === "fun" ? "Make it educational" : "Make it funny" }))}>{version.tone === "fun" ? "Make it educational" : "Make it fun"}</Item>
          <Item icon={<Icon name="captions" />} hint="A file for YouTube" onChoose={() => void run(async () => setSaved({ ...await api.subtitles(project.id, version.id), about: "YouTube accepts this file as subtitles." }))}>Save subtitles</Item>
          <Item icon={<Icon name="text" />} hint="A Python file, made with Manim" onChoose={() => void run(async () => setSaved({ ...await api.code(project.id, version.id), about: "The first lines explain how to make the video again after you change the code." }))}>Save the code</Item>
          <Item icon={<Icon name="save" />} hint={state.job ? "Possible when no video is being made" : "Up to 4K"} disabled={state.job !== null} onChoose={() => setOpen("save")}>Save in another quality</Item>
        </Menu>
      </div>
      {asking && <WhatWasWrong key={version.id} project={project} version={version} busy={busy} run={run} onClose={() => setAsking(false)} />}
      {!asking && opinion && state.settings.defaults.learn && <p className="fact" role="status">{opinion.good ? (project.document ? "Thank you." : "Thank you. Videos about similar ideas will follow this one.") : opinion.wrong.length ? "Thank you. This picture will not be used for that again." : "Thank you. Try again uses what you said."}</p>}
      {saved && <p className="fact" role="status"><strong>{saved.name}</strong> is in the output folder. {saved.about}</p>}
      {moments.length > 1 && (
        <details className="moments"><summary>Jump to a moment</summary><ul>
          {moments.map((s, i) => <li key={i}><button type="button" onClick={() => jump(s.start!)}><time>{clock(s.start!)}</time>{s.text}</button></li>)}
        </ul></details>
      )}
      {open === "words" && <WordsDialog {...dialog} />}
      {open === "look" && <LookDialog {...dialog} state={state} />}
      {open === "save" && <SaveDialog {...dialog} />}
    </>
  );
}

export function Thread({ project, state, run }: { project: Project; state: State; run: Run }) {
  const [text, setText] = useState("");
  const [base, setBase] = useState<string | null>(null);
  const [dropped, setDropped] = useState<File | null>(null);
  const end = useRef<HTMLLIElement>(null);
  const seen = useRef(new Set<string>());  // versions that were made while looking, so they may start by themselves
  const { job } = state, mine = job?.project === project.id, place = state.waiting.indexOf(project.id);  // -1: not in the line
  const busy = mine || place >= 0;  // other projects may work, this one then waits in the line
  const count = project.versions.length, last = project.versions.at(-1)!;
  if (last.status === "working" || last.status === "waiting") seen.current.add(last.id);
  useLayoutEffect(() => { setBase(null); end.current?.scrollIntoView({ block: "start" }); }, [count, last.status]);

  const done = project.versions.filter((v) => v.video), target = done.find((v) => v.id === base) ?? done.at(-1);
  const pictures = (project.pictures ?? []).map((p, i) => ({ ...p, src: pictureUrl(project.id, i) }));
  const send = async () => { if (await run(() => api.add(project.id, { kind: "change", base: target!.id, text }))) setText(""); };

  return (
    <main className="thread">
      <ol className="turns">
        {project.versions.map((v, i) => {
          const latest = v === last;
          return (
            <li key={v.id} ref={latest ? end : undefined}>
              <p className="request">{i === 0 && project.document && <span className="attached"><Icon name="file" />{project.document.name}</span>}{v.request}{v.answers?.map((a) => <span key={a.question} className="told">{a.answer}</span>)}</p>
              <div className="answer">
                  {v.status === "working" && mine ? <Working job={job} version={v} usual={v.kind === "new" || v.kind === "retry" ? state.usual : null} />
                    : v.status === "waiting" ? <p role="status">{place > 0 ? `${place + 1} videos are before this one.` : "This video is next."} It starts by itself, and you can write more ideas meanwhile.</p>
                    : v.status === "questions" ? <Questions project={project} version={v} busy={busy} run={run} />
                    : v.status === "plan" ? <PlanEditor project={project} version={v} busy={busy} run={run} />
                    : v.video ? <Finished project={project} version={v} latest={latest} fresh={latest && seen.current.has(v.id)} busy={busy} state={state} run={run} onBase={() => setBase(v.id)} />
                    : <>
                        <p>{v.message ?? "There is no video here."}</p>
                        {latest && <button type="button" className="main" disabled={busy} onClick={() => run(() => api.add(project.id, { kind: "retry" }))}><Icon name="again" />Try again</button>}
                      </>}
                  {v.details && <details className="moments"><summary>Technical details</summary><pre>{v.details}</pre></details>}
                  {v.video && count > 1 && <p className="hidden">Version {i + 1}</p>}
              </div>
            </li>
          );
        })}
      </ol>
      <div className="dock"><div className="column">
        <Composer value={text} onChange={setText} label="Ask for a change" most={400} onPhoto={setDropped}
          placeholder={mine ? "Making your video" : place >= 0 ? "Waiting for its turn" : last.status === "questions" ? "Answer the question above first" : last.status === "plan" ? "Check the steps above first" : done.length ? "What should be different? Everything else stays" : "Try again, or start a new video"}
          ready={!busy && !!target && text.trim().length > 2} onSend={() => void send()} onStop={busy ? () => void api.stop(project.id) : undefined}
          above={<>
            {base && target && <p className="base">Changing the version “{target.request.length > 50 ? `${target.request.slice(0, 50)}…` : target.request}”<button type="button" className="bare" aria-label="Change the newest version instead" onClick={() => setBase(null)}><Icon name="close" /></button></p>}
            <PictureChips items={pictures} />
          </>}
          tools={<><AddPicture taken={pictures.map((p) => p.name)} disabled={busy} dropped={dropped} onDone={() => setDropped(null)} onAdd={(p) => run(() => api.addPicture(project.id, p))} /><span className="space" />{!busy && target && <Talk state={state} text={text} onText={(all) => setText(all.slice(0, 400))} />}</>} />
        <p className="under">The AI can make mistakes. Check the facts before you share a video.</p>
      </div></div>
    </main>
  );
}
