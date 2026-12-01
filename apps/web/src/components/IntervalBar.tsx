import type { Job } from "../data";

// Plots when a job could have been posted over the last 7 days. Shaded band = the strict 24h window.
// A point is a verified original publish time; a solid span is a bounded interval; a dashed span is open-ended.
const DAYS = 7;
export function IntervalBar({ job, scale = false }: { job: Job; scale?: boolean }) {
  const now = Date.now(), lo = now - DAYS * 864e5;
  const x = (t: number) => Math.min(100, Math.max(0, ((t - lo) / (now - lo)) * 100));
  const pub = job.original_published_at ? new Date(job.original_published_at).getTime() : null;
  const e = job.earliest_possible_at ? new Date(job.earliest_possible_at).getTime() : null;
  const l = job.latest_possible_at ? new Date(job.latest_possible_at).getTime() : null;
  let label: string;
  let mark: JSX.Element | null = null;
  const oldest = pub ?? l;
  if (oldest && oldest < lo) {
    mark = <span className="old" />;   // off the left edge: posted more than 7 days ago
    label = pub ? `Published ${new Date(pub).toLocaleDateString()}, more than 7 days ago` : `Posted more than 7 days ago`;
  } else if (pub) {
    mark = <span className="pt" style={{ left: `${x(pub)}%` }} />;
    label = `Published ${new Date(pub).toLocaleString()}`;
  } else if (l) {
    const a = e ? x(e) : 0, b = x(l);
    mark = <span className={e ? "span" : "open"} style={{ left: `${a}%`, width: `${Math.max(1, b - a)}%` }} />;
    label = e ? `Posted between ${new Date(e).toLocaleString()} and ${new Date(l).toLocaleString()}` : `Posted no later than ${new Date(l).toLocaleString()}`;
  } else {
    label = "Posting time unknown";
  }
  return (
    <div>
      <div className="ib" role="img" aria-label={label} title={label}>
        <span className="track" />
        <span className="win" style={{ left: `${x(now - 864e5)}%` }} />
        {mark}
      </div>
      {scale && <div className="ib-scale"><span>7 days ago</span><span>24h window</span></div>}
    </div>
  );
}
