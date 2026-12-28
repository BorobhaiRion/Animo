/** One line icon per action, drawn on a 24 by 24 grid. */
const FRAME = "M4.5 5h15a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-15a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z";
const RING = "M12 3.5a8.5 8.5 0 1 0 0 17a8.5 8.5 0 1 0 0-17z";
const PATHS = {
  plus: "M12 5v14M5 12h14",
  sidebar: `${FRAME}M9.5 5v14`,
  write: "M11 5H6a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-5M10 14l1-3.5 7.5-7.5a1.8 1.8 0 0 1 2.5 2.5L13.5 13z",
  dots: "M5.5 12h.01M12 12h.01M18.5 12h.01",
  send: "M12 19V5M6 11l6-6 6 6",
  stop: "M8 8h8v8H8z",
  voice: "M4 10.5v3M8 7.5v9M12 4.5v15M16 8.5v7M20 10.5v3",
  mic: "M12 3.500a3 3 0 0 0-3 3V11.500a3 3 0 0 0 6 0V6.500a3 3 0 0 0-3-3zM5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3M9 21h6",
  clock: `${RING}M12 7.5V12l3 2`,
  sliders: "M4 8h8.8M17.2 8H20M4 16h2.8M11.2 16H20M15 5.8a2.2 2.2 0 1 0 0 4.4a2.2 2.2 0 1 0 0-4.4zM9 13.8a2.2 2.2 0 1 0 0 4.4a2.2 2.2 0 1 0 0-4.4z",
  folder: "M3.5 18V6.5a1 1 0 0 1 1-1H9l2 2.5h8.5a1 1 0 0 1 1 1V18a1 1 0 0 1-1 1h-15a1 1 0 0 1-1-1z",
  captions: `${FRAME}M7 15h5M14.5 15H17M7 11.5h2.5M12 11.5h5`,
  again: "M19.5 12a7.5 7.5 0 1 1-2.2-5.3L19.5 9M19.5 4.5V9H15",
  text: "M5 7.5V5h14v2.5M12 5v14M9.5 19h5",
  check: "M5 12.5l4.5 4.5L19 7.5",
  down: "M7 10l5 5 5-5",
  close: "M6.5 6.5l11 11M17.5 6.5l-11 11",
  image: `${FRAME}M4 16.5l4.5-4.5 3.5 3.5 2.5-2.5 5.5 5M15.5 8.8h.01`,
  settings: "M12 8.8a3.2 3.2 0 1 0 0 6.4a3.2 3.2 0 1 0 0-6.4zM10.4 5.3L10.6 2.9L13.4 2.9L13.6 5.3L15.6 6.1L17.5 4.6L19.4 6.5L17.9 8.4L18.7 10.4L21.1 10.6L21.1 13.4L18.7 13.6L17.9 15.6L19.4 17.5L17.5 19.4L15.6 17.9L13.6 18.7L13.4 21.1L10.6 21.1L10.4 18.7L8.4 17.9L6.5 19.4L4.6 17.5L6.1 15.6L5.3 13.6L2.9 13.4L2.9 10.6L5.3 10.4L6.1 8.4L4.6 6.5L6.5 4.6L8.4 6.1z",
  chip: "M7 7h10v10H7zM10 3.5V7M14 3.5V7M10 17v3.5M14 17v3.5M3.5 10H7M3.5 14H7M17 10h3.5M17 14h3.5",
  file: "M7 3.5h7l4.5 4.5V19.500a1 1 0 0 1-1 1h-10.500a1 1 0 0 1-1-1v-15a1 1 0 0 1 1-1zM14 3.5V8h4.500M9 12.500h6M9 16h6",
  table: `${FRAME}M4 10h16M4 14.500h16M10 5v14`,
  info: `${RING}M12 11.5v4.5M12 8h.01`,
  video: `${FRAME}M10 9.2v5.6l4.8-2.8z`,
  save: "M12 4v11M7 10.5l5 5 5-5M5 20h14",
  pen: "M5 19l1-4L16.5 4.5a2.1 2.1 0 0 1 3 3L9 18z",
  good: "M7.500 11v8.500H4V11zM7.500 11l4-7.500a2 2 0 0 1 2 2V9.500h5a1.800 1.800 0 0 1 1.800 2.100l-1.200 6.400a1.800 1.800 0 0 1-1.800 1.500H7.500",
  bad: "M16.500 13V4.500H20V13zM16.500 13l-4 7.500a2 2 0 0 1-2-2v-4h-5a1.800 1.800 0 0 1-1.800-2.100L4.900 6a1.800 1.800 0 0 1 1.800-1.500h9.800",
  outside: "M9 5H5v14h14v-4M13 5h6v6M19 5l-9 9",
} as const;

export type IconName = keyof typeof PATHS;
export const Icon = ({ name }: { name: IconName }) => <svg className={`icon ${name}`} viewBox="0 0 24 24" aria-hidden="true"><path d={PATHS[name]} /></svg>;

/** The wave of the logo. It moves while the app is working. */
export const Wave = ({ moving = false }: { moving?: boolean }) => (
  <svg className={moving ? "wave moving" : "wave"} viewBox="0 0 32 32" aria-hidden="true">
    <rect width="32" height="32" rx="9" /><path d="M5 19c3.5 0 3.5-9 7-9s3.5 13 7 13 3.5-9 8-9" pathLength={1} />
  </svg>
);
