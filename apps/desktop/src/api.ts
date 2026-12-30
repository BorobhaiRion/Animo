/** Everything the window knows about the engine service. */

export type Model = {
  id: string; name: string; size: number; license: string; min_ram_gb: number; summary: string;
  own: boolean; installed: boolean; have: number; fits: boolean; recommended: boolean;
  /** "main" does every step, "artist" also writes code, "planner" cannot make a video without another one. */
  role: "main" | "planner" | "artist";
  /** How much of a PC it needs, which steps it can do, and whether we have made videos with it. */
  level: Level; jobs: Step[]; tested: boolean;
};
export type Level = "light" | "standard" | "strong" | "workstation";
/** The steps from an idea to a video. */
export type Step = "read" | "plan" | "build" | "check" | "draw";
export type Job = { project: string; version: string; stage: string; plan: string[]; elapsed: number };
export type Download = { id: string; done: number; size: number; error: string | null };
export type Listed = { id: string; title: string; changed: number; missing: boolean; poster: string | null };
/** Two plans of which the better one stays, one plan with every picture checked, or everything in one go. */
export type Mode = "free" | "best" | "thorough" | "fast";
/** What new videos start with, and how the app looks. */
export type Tone = "learn" | "fun";
export type Defaults = { tone: Tone; whom: string; theme: "system" | "light" | "dark"; shape: string; seconds: number; quality: string; style: string; voice: string; check_plan: boolean; ask: boolean; learn: boolean; sounds: boolean; speaks: string; mode: Mode };
export type State = { settings: { model: string; planner: string; steps: Record<Step, string>; place: string; defaults: Defaults }; models: Model[]; job: Job | null; waiting: string[]; usual: number | null; team: { helper: string; ready: boolean }; download: Download | null; projects: Listed[]; learned: { liked: number; wrong: number }; listen: { installed: boolean; size: number; languages: { id: string; name: string }[] };
  voice: { installed: boolean; size: number; voices: { id: string; name: string; language: string }[] } };
/** A head goes on a stick figure. "data" is a PNG as a data address. */
export type NewPicture = { name: string; use: "head" | "picture"; data: string };
/** A Markdown file, a text or a table. The program looks into it before the video is made. */
export type NewDocument = { name: string; text: string };
export type Found = { text: string; title: string; words: number; tables: { title: string; rows: number; columns: number; figure: string }[]; ideas: { text: string; kind: string }[] };
export type NewVideo = { document?: NewDocument;  prompt: string; shape: string; seconds: number; quality: string; name: string; pictures: NewPicture[]; style: string; voice: string; check_plan: boolean; mode: Mode; tone: Tone; whom: string };
export type Words = { id: number; kind: string; text: string };
/** What the user thinks of a video. "wrong" are names of pictures, "reasons" are ids. */
export type Opinion = { good: boolean; wrong: string[]; reasons: string[]; text: string };
export type Version = {
  id: string; kind: string; request: string; shape: string; quality: string; status: "waiting" | "working" | "questions" | "plan" | "done" | "failed" | "stopped"; style?: string; voice?: string; sounds?: boolean; tone?: Tone; did?: string[];
  questions?: { question: string; answers: string[] }[]; answers?: { question: string; answer: string }[];
  plan: string[]; video: string | null; message: string | null; details: string | null; took: number | null;
  duration?: number; feedback?: Opinion | null; drawn?: string[]; poster: boolean; texts: Words[]; said?: { kind: string; text: string; start?: number }[];
};
export type Project = { id: string; title: string; prompt: string; seconds: number; folder: string; versions: Version[]; pictures?: { name: string; use: "head" | "picture" }[]; document?: { name: string } };

/** Sent after every action, so the window shows its result at once. */
export const CHANGED = "claw-changed";

async function call<T>(path: string, body?: unknown, tells = true): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, body === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
  } catch {
    throw new Error("Manim-Claw is not running any more. Close this window and open the app again.");
  }
  const data = await response.json().catch(() => ({ error: "Open Manim-Claw from its own window." }));
  if (!response.ok) throw new Error(data.error ?? "Something went wrong. Try again.");
  if (body !== undefined && tells) dispatchEvent(new Event(CHANGED));
  return data as T;
}

export const api = {
  state: () => call<State>("/api/state"),
  project: (id: string) => call<Project>(`/api/projects/${id}`),
  create: (video: NewVideo) => call<{ id: string }>("/api/projects", video),
  lookInto: (document: NewDocument & { pdf?: string }) => call<Found>("/api/document", document),
  add: (project: string, body: { kind: string; base?: string; text?: string; shape?: string; changes?: Record<number, string>; style?: string; voice?: string }) =>
    call(`/api/projects/${project}/versions`, body),
  setDefaults: (changes: Partial<Defaults>) => call("/api/defaults", changes),
  rename: (project: string, title: string) => call(`/api/projects/${project}/rename`, { title }),
  usePlan: (project: string, version: string, plan: string[]) => call(`/api/projects/${project}/plan`, { version, plan }),
  code: (project: string, version: string) => call<{ name: string }>(`/api/projects/${project}/code`, { version }),
  subtitles: (project: string, version: string) => call<{ name: string }>(`/api/projects/${project}/subtitles`, { version }),
  answer: (project: string, version: string, answers: string[]) => call(`/api/projects/${project}/answers`, { version, answers }),
  judge: (project: string, version: string, opinion: Partial<Opinion>) => call(`/api/projects/${project}/opinion`, { version, ...opinion }),
  forgetLessons: () => call("/api/lessons/forget", {}),
  useFor: (step: Step, id: string) => call("/api/step", { step, id }),
  listen: (sound: string, more = false) => call<{ text: string }>("/api/listen", { sound, more }, !more),
  beginListening: () => call("/api/listen/begin", {}, false),
  downloadListen: () => call("/api/listen/download", {}),
  downloadVoice: () => call("/api/voice/download", {}),
  addPicture: (project: string, picture: NewPicture) => call(`/api/projects/${project}/pictures`, picture),
  save: (project: string, version: string, quality: string, fps: number) =>
    call<{ name: string }>(`/api/projects/${project}/save`, { version, quality, fps }),
  showOutput: (project: string) => call(`/api/projects/${project}/show`, {}),
  openPage: (page: "source" | "licences") => call("/api/page", { page }),
  choosePlace: () => call("/api/place", {}),
  openProject: () => call<{ id: string | null }>("/api/open", {}),
  forget: (project: string) => call(`/api/projects/${project}/forget`, {}),
  stop: (project?: string) => call("/api/stop", { project }),
  downloadModel: (id: string) => call("/api/models/download", { id }),
  stopDownload: () => call("/api/models/stop", {}),
  addModel: (link: string) => call<{ id: string }>("/api/models/add", { link }),
};

export const pictureUrl = (project: string, number: number) => `/pictures/${project}/${number}`;
export const posterUrl = (project: string, version: string) => `/posters/${project}/${version}`;
export const videoUrl = (project: string, version: string) => `/videos/${project}/${version}`;
/** "C:\\Users\\Ana\\Documents\\Manim-Claw" is easier to read as "Documents > Manim-Claw". */
export const shortPath = (path: string) => path.split(/[\\/]/).filter(Boolean).slice(-2).join(" \u203a ");
export const gigabytes = (bytes: number) => `${(bytes / 1e9).toFixed(1)} GB`;
export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;
