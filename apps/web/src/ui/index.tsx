import type { ReactNode } from "react";
import { Inbox } from "lucide-react";
import { motion } from "motion/react";
import type { Counts, Job, Klass } from "../data";
import { KLASS } from "../data";

export const SP_COLOR: Record<Klass, string> = { A: "var(--a)", B: "var(--b)", C: "var(--c)", D: "var(--d)", E: "var(--e)" };
export const Sp = ({ k }: { k: Klass }) => <span className={`sp sp-${k}`} title={`${k}: ${KLASS[k]}`} aria-label={`Sponsorship ${k}, ${KLASS[k]}`}>{k}</span>;

// Deterministic monogram colour from the company name (hue only; lightness fixed for contrast in both themes)
export function Monogram({ name, lg }: { name: string; lg?: boolean }) {
  const words = name.replace(/[^A-Za-z0-9 ]/g, " ").trim().split(/\s+/).filter(Boolean);
  const init = ((words[0]?.[0] ?? "?") + (words[1]?.[0] ?? words[0]?.[1] ?? "")).toUpperCase();
  let h = 0; for (const c of name) h = (h * 31 + c.charCodeAt(0)) % 360;
  return <span className={`mono${lg ? " lg" : ""}`} aria-hidden style={{ background: `hsl(${h} 32% 50% / .16)`, color: `hsl(${h} 45% 62%)` }}>{init}</span>;
}

export function Ring({ value, size = 36, muted }: { value: number | null; size?: number; muted?: boolean }) {
  const r = size / 2 - 3, c = 2 * Math.PI * r, v = value ?? 0;
  return (
    <svg className="ring" width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={value === null ? "Not ranked" : `Rank score ${Math.round(v)} of 100`}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--line)" strokeWidth="3" />
      {value !== null && <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={muted ? "var(--text-4)" : "var(--brass)"} strokeWidth="3" strokeLinecap="round"
        strokeDasharray={`${(v / 100) * c} ${c}`} transform={`rotate(-90 ${size / 2} ${size / 2})`} />}
      <text x="50%" y="50%" dominantBaseline="central" textAnchor="middle">{value === null ? "–" : Math.round(v)}</text>
    </svg>
  );
}

export function Bars({ data, labels, colors, max, empty = "No data yet." }: { data: Counts; labels?: Record<string, string>; colors?: Record<string, string>; max?: number; empty?: string }) {
  const e = Object.entries(data).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
  const m = max ?? Math.max(1, ...e.map(x => x[1]));
  if (!e.length) return <p className="t3 sm">{empty}</p>;
  return <div className="bars">{e.map(([k, v]) => (
    <div className="bar" key={k}><span className="ellipsis t2">{labels?.[k] ?? k}</span>
      <span className="track"><i style={{ width: `${(v / m) * 100}%`, background: colors?.[k] }} /></span><span className="v">{v.toLocaleString()}</span></div>))}</div>;
}

export function Stack({ data, colors, labels }: { data: Counts; colors: Record<string, string>; labels?: Record<string, string> }) {
  const total = Object.values(data).reduce((a, b) => a + b, 0);
  if (!total) return <p className="t3 sm">No data yet.</p>;
  const keys = Object.keys(colors).filter(k => data[k]);
  return (<div>
    <div className="stack" role="img" aria-label={keys.map(k => `${labels?.[k] ?? k}: ${data[k]}`).join(", ")}>{keys.map(k => <span key={k} style={{ width: `${(data[k] / total) * 100}%`, background: colors[k] }} />)}</div>
    <div className="legend-row">{keys.map(k => <span key={k}><i style={{ background: colors[k] }} />{labels?.[k] ?? k} <b className="num">{data[k].toLocaleString()}</b></span>)}</div>
  </div>);
}

export const Empty = ({ icon, title, children }: { icon?: ReactNode; title: string; children?: ReactNode }) =>
  <div className="empty">{icon ?? <Inbox />}<h2>{title}</h2><div className="sm">{children}</div></div>;

// When could this job have been posted, over the last 7 days? Shaded band = strict 24h window.
export function IntervalBar({ job, scale }: { job: Job; scale?: boolean }) {
  const now = Date.now(), lo = now - 7 * 864e5, x = (t: number) => Math.min(100, Math.max(0, ((t - lo) / (now - lo)) * 100));
  const pub = job.original_published_at ? +new Date(job.original_published_at) : null;
  const e = job.earliest_possible_at ? +new Date(job.earliest_possible_at) : null;
  const l = job.latest_possible_at ? +new Date(job.latest_possible_at) : null;
  const oldest = pub ?? l;
  let mark: ReactNode = null, label = "Posting time unknown";
  if (oldest && oldest < lo) { mark = <span className="old" />; label = "Posted more than 7 days ago"; }
  else if (pub) { mark = <span className="pt" style={{ left: `${x(pub)}%` }} />; label = `Published ${new Date(pub).toLocaleString()}`; }
  else if (l) { const a = e ? x(e) : 0, b = x(l); mark = <span className="span" style={{ left: `${a}%`, width: `${Math.max(1.5, b - a)}%`, opacity: e ? 1 : .5 }} />;
    label = e ? `Posted between ${new Date(e).toLocaleString()} and ${new Date(l).toLocaleString()}` : `Posted no later than ${new Date(l).toLocaleString()}`; }
  return (<div><div className="ib" role="img" aria-label={label} title={label}><span className="track" /><span className="win" style={{ left: `${x(now - 864e5)}%` }} />{mark}</div>
    {scale && <div className="ib-scale"><span>7 days ago</span><span>last 24h</span></div>}</div>);
}

// The 24h dial: each verified original posting from the last 24 hours sits at its posting time (local clock).
export function Dial({ jobs, onPick }: { jobs: Job[]; onPick?: (j: Job) => void }) {
  const S = 300, C = S / 2, R = 118, now = new Date();
  const angle = (d: Date) => ((d.getHours() + d.getMinutes() / 60) / 24) * 2 * Math.PI - Math.PI / 2;
  const pt = (a: number, r: number) => [C + r * Math.cos(a), C + r * Math.sin(a)];
  const recent = jobs.filter(j => j.original_published_at && now.getTime() - +new Date(j.original_published_at) <= 864e5);
  const [hx, hy] = pt(angle(now), R - 14);
  return (
    <div className="dial">
      <svg viewBox={`0 0 ${S} ${S}`} role="img" aria-label={`${recent.length} roles with a verified posting time in the last 24 hours, plotted by hour posted`}>
        <circle className="face" cx={C} cy={C} r={R + 18} />
        {Array.from({ length: 96 }, (_, i) => { const a = (i / 96) * 2 * Math.PI - Math.PI / 2, major = i % 12 === 0, [x1, y1] = pt(a, R + (major ? 4 : 10)), [x2, y2] = pt(a, R + 16);
          return <line key={i} className={`tick${major ? " major" : ""}`} x1={x1} y1={y1} x2={x2} y2={y2} />; })}
        {[0, 6, 12, 18].map(h => { const [x, y] = pt((h / 24) * 2 * Math.PI - Math.PI / 2, R - 14); return <text key={h} className="lab" x={x} y={y} textAnchor="middle" dominantBaseline="central">{String(h).padStart(2, "0")}</text>; })}
        <motion.line className="hand" x1={C} y1={C} x2={hx} y2={hy} initial={{ pathLength: 0, opacity: 0 }} animate={{ pathLength: 1, opacity: 1 }} transition={{ duration: 0.8, ease: [0.2, 0.8, 0.2, 1] }} /><circle cx={C} cy={C} r={3} fill="var(--text)" />
        {recent.map((j, i) => { const d = new Date(j.original_published_at!), [x, y] = pt(angle(d), R - 34 - (i % 4) * 11);
          return <g key={j.id} style={{ cursor: onPick ? "pointer" : undefined }} onClick={() => onPick?.(j)}><title>{`${j.title}, ${j.company_name}, ${d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}`}</title>
            <motion.circle className="post-ring" cx={x} cy={y} r={j.eligible ? 7 : 5} initial={{ scale: 0, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} style={{ transformOrigin: `${x}px ${y}px` }} transition={{ delay: 0.35 + i * 0.035, type: "spring", stiffness: 380, damping: 18 }} />
            <motion.circle className="post" cx={x} cy={y} r={j.eligible ? 3.6 : 2.4} opacity={j.eligible ? 1 : .55} initial={{ scale: 0 }} animate={{ scale: 1 }} style={{ transformOrigin: `${x}px ${y}px` }} transition={{ delay: 0.3 + i * 0.035, type: "spring", stiffness: 420, damping: 16 }} /></g>; })}
        <text x={C} y={C + 34} textAnchor="middle" className="lab">now {now.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}</text>
      </svg>
      <div className="dial-key"><span><i style={{ width: 8, height: 8 }} />Eligible</span><span><i style={{ width: 5, height: 5, opacity: .55 }} />Other relevant</span><span>{recent.length} posted in 24h</span></div>
    </div>
  );
}

// Segmented control with a thumb that slides between options (shared layout animation).
import { motion as m } from "motion/react";
import { spring as sp } from "./motion";
export function Seg<T extends string>({ id, value, options, onChange, label }: { id: string; value: T; options: readonly (readonly [T, ReactNode, number?])[]; onChange: (v: T) => void; label: string }) {
  return (
    <div className="seg" role="group" aria-label={label}>
      {options.map(([k, l, n]) => (
        <button key={k} aria-pressed={value === k} onClick={() => onChange(k)}>
          {value === k && <m.span layoutId={`seg-${id}`} className="seg-thumb" transition={sp} />}
          <span>{l}</span>{n !== undefined && <span className="n">{n.toLocaleString()}</span>}
        </button>))}
    </div>
  );
}
