import { useEffect, useState } from "react";
import type { Job } from "../data";
import { COUNTRY, FAMILY, FRESH, KLASS, fmtTime, loadDescriptions, safeUrl } from "../data";
import { useTracker, STAGES } from "../tracker";
import { IntervalBar } from "./IntervalBar";
import { K } from "./bits";

export function JobDetail({ job }: { job: Job }) {
  const [desc, setDesc] = useState<string | null>(null);
  const { get, set } = useTracker();
  const app = get(job.id);
  useEffect(() => { setDesc(null); loadDescriptions().then(d => setDesc(d[job.id] ?? "")).catch(() => setDesc("")); }, [job.id]);
  const sp = job.sponsorship_class;
  return (
    <article className="d-pad" aria-labelledby="jd-title">
      <div className="d-head">
        <div className="sub">{job.company_name}</div>
        <h1 id="jd-title">{job.title}</h1>
        <div className="sub">{job.location ?? "Location not stated"}{job.arrangement ? ` · ${job.arrangement}` : ""}{job.employment_type ? ` · ${job.employment_type}` : ""}</div>
      </div>
      <div style={{ display: "flex", gap: 8, margin: "16px 0", flexWrap: "wrap", alignItems: "center" }}>
        {safeUrl(job.apply_url) ? <a className="btn primary" href={safeUrl(job.apply_url)} target="_blank" rel="noopener noreferrer">Open application page</a> : <span className="warn">Application link failed validation</span>}
        <select aria-label="Tracking stage" value={app?.stage ?? ""} onChange={e => set(job, e.target.value || null)}>
          <option value="">Not tracked</option>{STAGES.map(s => <option key={s} value={s}>{s}</option>)}
        </select>
        <span className="tag">{job.priority.replace("_", " ")}</span>
      </div>

      {!job.eligible && <div className="claim bad"><b>Not in the eligible feed.</b>{job.gate_reasons.map(r => <q key={r}>{r}</q>)}</div>}

      <h2 style={{ marginTop: 24 }}>How do we know this?</h2>
      <div className={`claim ${job.original_published_at ? "ok" : "unk"}`}>
        <b>Posting time: {FRESH[job.freshness_class] ?? job.freshness_class}</b>
        <q>{job.freshness_reason}</q>
        <div style={{ margin: "10px 0 4px", maxWidth: 420 }}><IntervalBar job={job} scale /></div>
        <q>{job.original_published_at ? `Original publication ${fmtTime(job.original_published_at)} ET` :
          job.latest_possible_at ? `Posted ${job.earliest_possible_at ? `after ${fmtTime(job.earliest_possible_at)} and ` : ""}no later than ${fmtTime(job.latest_possible_at)} ET` : "No source date."} First seen by ATLAS {fmtTime(job.first_observed_at)} ET.</q>
      </div>
      <div className={`claim ${sp === "A" ? "ok" : sp === "E" ? "bad" : "unk"}`}>
        <b><K k={sp} /> {KLASS[sp]}</b>
        <q>{job.sponsorship_signal}</q>
        {job.sponsorship_excerpt.map((e, i) => <q key={i}>{e.type === "posting_text" ? `From the posting: “${e.excerpt}”${(e as { note?: string }).note ? ` (${(e as { note?: string }).note})` : ""}` : `${e.dataset}: name match with “${e.employer_name}”`}</q>)}
        {sp !== "A" && sp !== "E" && <q>Employer-level evidence never confirms sponsorship for a specific role. Visa approval is never guaranteed.</q>}
      </div>
      <div className={`claim ${job.required_years !== null && job.required_years <= 2 ? "ok" : "unk"}`}>
        <b>Experience: {job.required_years === null ? "requirement not found" : `${job.required_years}+ years required`}{job.preferred_years ? `, ${job.preferred_years} preferred` : ""}</b>
        {job.masters_sub && <q>A master's degree may substitute for some experience.</q>}
        {job.experience_evidence.slice(0, 3).map(e => <q key={e}>“{e}”</q>)}
      </div>
      {job.needs_review && <div className="claim unk"><b>Open questions</b>{job.review_reasons.map(r => <q key={r}>{r}</q>)}</div>}

      <h2 style={{ marginTop: 24 }}>Fit</h2>
      <div className="bars">{Object.entries(job.score_breakdown).map(([k, v]) => (
        <div className="bar" key={k}><span>{k}</span><span className="b"><i style={{ width: `${v * 100}%` }} /></span><span className="score">{Math.round(v * 100)}</span></div>))}</div>
      <dl className="facts">
        <dt>Matched skills</dt><dd>{job.matched_skills.join(", ") || "None found"}</dd>
        <dt>Asked for, not on profile</dt><dd>{job.missing_skills.join(", ") || "None found"}</dd>
        <dt>Job family</dt><dd>{job.family ? FAMILY[job.family] : "—"}</dd>
        <dt>Countries</dt><dd>{job.countries.map(c => COUNTRY[c] ?? c).join(", ") || "Not detected"}</dd>
        <dt>Requisition</dt><dd>{job.requisition_id ?? "—"}</dd>
      </dl>

      <h2>Sources</h2>
      <table className="t"><thead><tr><th>Source</th><th>Dates reported</th><th>First seen</th><th>Status</th></tr></thead><tbody>
        {job.observations.map(o => <tr key={o.source_id}><td>{safeUrl(o.url) ? <a href={safeUrl(o.url)} target="_blank" rel="noopener noreferrer">{o.source_id}</a> : o.source_id}</td>
          <td>{o.raw_dates.map(d => `${d.name} (${d.semantics.replace(/_/g, " ")})`).join("; ") || "none"}</td><td>{fmtTime(o.first_seen_at)}</td><td>{o.active ? "listed" : "no longer listed"}</td></tr>)}
      </tbody></table>

      <h2 style={{ marginTop: 24 }}>Description</h2>
      <div className="desc">{desc === null ? "Loading…" : desc || "The source did not provide a description; open the application page."}</div>
    </article>
  );
}
