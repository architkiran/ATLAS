import type { Counts, Job, Klass } from "../data";
import { KLASS, ago, isVerified24h } from "../data";
import { IntervalBar } from "./IntervalBar";

export const K = ({ k }: { k: Klass }) => <span className={`k k-${k}`} title={KLASS[k]} aria-label={`Sponsorship ${k}: ${KLASS[k]}`}>{k}</span>;

export function JobRow({ job, selected, onSelect }: { job: Job; selected?: boolean; onSelect: () => void }) {
  return (
    <button className="row" aria-selected={selected} onClick={onSelect}>
      <K k={job.sponsorship_class} />
      <span style={{ minWidth: 0 }}>
        <div className="t">{job.title}</div>
        <div className="m">{job.company_name} · {job.location ?? "Location not stated"} · {isVerified24h(job) ? "verified, " : ""}{ago(job.original_published_at ?? job.latest_possible_at ?? job.first_observed_at)}</div>
      </span>
      <span className="ibcol"><IntervalBar job={job} /></span>
      <span className="score" title="Rank score (not a hiring probability)">{job.eligible ? Math.round(job.rank_score) : "—"}</span>
    </button>
  );
}

export function Bars({ data, labels, total }: { data: Counts; labels?: Record<string, string>; total?: number }) {
  const entries = Object.entries(data).sort((a, b) => b[1] - a[1]);
  const max = total ?? Math.max(1, ...entries.map(e => e[1]));
  if (!entries.length) return <p className="muted">No data yet.</p>;
  return <div className="bars">{entries.map(([k, v]) => (
    <div className="bar" key={k}><span>{labels?.[k] ?? k}</span><span className="b"><i style={{ width: `${(v / max) * 100}%` }} /></span><span className="score">{v.toLocaleString()}</span></div>
  ))}</div>;
}

export const Mark = () => (
  <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.5">
    <ellipse cx="10" cy="10" rx="8.5" ry="8.5" /><ellipse cx="10" cy="10" rx="5.5" ry="4.5" /><ellipse cx="10.5" cy="9.5" rx="2.2" ry="1.6" />
  </svg>
);
