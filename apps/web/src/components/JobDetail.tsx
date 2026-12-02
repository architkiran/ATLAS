import { useEffect, useState } from "react";
import { AlertTriangle, BadgeCheck, Briefcase, CircleHelp, Clock, ExternalLink, FileSearch, Landmark, Layers, ShieldAlert, ShieldCheck } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import type { Job } from "../data";
import { COUNTRY, FAMILY, FRESH, KLASS, fmtTime, loadDescriptions, money, safeUrl } from "../data";
import { STAGES, track, tracker, type Stage } from "../store/tracker";
import { activeResume, resumes } from "../store/resume";
import { rerank } from "../score";
import { IntervalBar, Monogram, Ring, Sp } from "../ui";
import { spring } from "../ui/motion";

type Tab = "evidence" | "fit" | "sources" | "description";

export function JobDetail({ job }: { job: Job }) {
  const [tab, setTab] = useState<Tab>("evidence");
  const [desc, setDesc] = useState<string | null>(null);
  const apps = tracker.use(); const rs = resumes.use();
  const app = apps[job.id];
  const r = rs.rerank ? activeResume(rs) : null;
  const fit = rerank(job, r);
  useEffect(() => { setDesc(null); loadDescriptions().then(d => setDesc(d[job.id] ?? "")).catch(() => setDesc("")); }, [job.id]);
  const url = safeUrl(job.apply_url);
  return (
    <motion.article aria-labelledby="jd-title" key={job.id} initial={{ opacity: 0, x: 14 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: .28, ease: [0.2, 0.8, 0.2, 1] }}>
      <header className="detail-head">
        <div className="row-flex" style={{ gap: 12 }}>
          <Monogram name={job.company_name} lg />
          <div className="grow"><div className="t3 sm">{job.company_name}</div><h1 id="jd-title">{job.title}</h1>
            <div className="t3 sm">{[job.location ?? "Location not stated", job.arrangement, job.employment_type, money(job)].filter(Boolean).join(" · ")}</div></div>
          <Ring value={job.eligible ? fit.score : null} size={48} muted={!job.eligible} />
        </div>
        <div className="detail-actions">
          {url ? <a className="btn primary lg" href={url} target="_blank" rel="noopener noreferrer"><ExternalLink />Open application</a>
            : <span className="pill bad">Application link failed validation</span>}
          <select className="input" aria-label="Tracking stage" value={app?.stage ?? ""} onChange={e => track(job, (e.target.value || null) as Stage | null)} style={{ height: 38 }}>
            <option value="">Not tracked</option>{STAGES.map(s => <option key={s} value={s}>{s[0].toUpperCase() + s.slice(1)}</option>)}
          </select>
          <span className="pill" style={{ textTransform: "capitalize" }}>{job.priority.replace("_", " ")}</span>
          {r && <span className="pill brass">Ranked with {r.name}</span>}
        </div>
        <div className="tabs" role="tablist">
          {([["evidence", "Evidence", ShieldCheck], ["fit", "Fit", Layers], ["sources", "Sources", FileSearch], ["description", "Description", Briefcase]] as const).map(([k, l, I]) =>
            <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}><I size={14} />{l}{tab === k && <motion.span layoutId="tab-line" className="tab-line" transition={spring} />}</button>)}
        </div>
      </header>
      <AnimatePresence mode="wait">
        <motion.div key={tab + job.id} className="detail-body" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -4 }} transition={{ duration: .22, ease: [0.2, 0.8, 0.2, 1] }}>
          {!job.eligible && <div className="claim bad"><span className="ic"><AlertTriangle /></span><div><h3>Not in your eligible feed</h3>{job.gate_reasons.map(g => <p key={g} className="why">{g}</p>)}</div></div>}
          {tab === "evidence" && <Evidence job={job} />}
          {tab === "fit" && <Fit job={job} matched={fit.matched} missing={fit.missing} resumeName={r?.name} />}
          {tab === "sources" && <Sources job={job} />}
          {tab === "description" && <div className="desc">{desc === null ? <div className="skeleton" style={{ height: 200 }} /> : desc || "The source did not provide a description. Open the application page for details."}</div>}
        </motion.div>
      </AnimatePresence>
    </motion.article>
  );
}

function Evidence({ job }: { job: Job }) {
  const sp = job.sponsorship_class;
  const tone = job.original_published_at && job.freshness_class === "verified_original" ? "ok" : "unk";
  return (<>
    <section className={`claim ${tone}`}><span className="ic">{tone === "ok" ? <BadgeCheck /> : <Clock />}</span><div>
      <h3>Posting time: {FRESH[job.freshness_class] ?? job.freshness_class}</h3><p className="why">{job.freshness_reason}</p>
      <div style={{ margin: "12px 0 4px", maxWidth: 440 }}><IntervalBar job={job} scale /></div>
      <p className="why">{job.original_published_at ? `Original publication ${fmtTime(job.original_published_at)} ET.` : job.latest_possible_at
        ? `Posted ${job.earliest_possible_at ? `after ${fmtTime(job.earliest_possible_at)} and ` : ""}no later than ${fmtTime(job.latest_possible_at)} ET.` : "The source gives no date."} First seen by ATLAS {fmtTime(job.first_observed_at)} ET.</p>
    </div></section>
    <section className={`claim ${sp === "A" ? "ok" : sp === "E" ? "bad" : "unk"}`}><span className="ic">{sp === "E" ? <ShieldAlert /> : sp === "A" ? <ShieldCheck /> : <Landmark />}</span><div>
      <h3 className="row-flex"><Sp k={sp} />{KLASS[sp]}</h3><p className="why">{job.sponsorship_signal}</p>
      {job.sponsorship_excerpt.map((e, i) => <div key={i} className="quote">{e.type === "posting_text" ? <>“{e.excerpt}”{(e as { note?: string }).note && <div className="t3 xs" style={{ marginTop: 4 }}>{(e as { note?: string }).note}</div>}</>
        : <>Official register ({e.dataset?.replace(/_/g, " ")}): name match with “{e.employer_name}”. Legal entity not verified.</>}</div>)}
      {sp !== "A" && sp !== "E" && <p className="why" style={{ marginTop: 8 }}>Employer history never confirms sponsorship for a specific role, and no visa approval is implied.</p>}
    </div></section>
    <section className={`claim ${job.required_years !== null && job.required_years <= 2 ? "ok" : "unk"}`}><span className="ic">{job.required_years === null ? <CircleHelp /> : <Briefcase />}</span><div>
      <h3>Experience: {job.required_years === null ? "requirement not found" : `${job.required_years}+ years required`}{job.preferred_years ? `, ${job.preferred_years} preferred` : ""}</h3>
      {job.masters_sub && <p className="why">A master's degree may substitute for some experience.</p>}
      {job.experience_evidence.slice(0, 3).map(e => <div key={e} className="quote">“{e}”</div>)}
    </div></section>
    {job.deadline && <section className="claim unk"><span className="ic"><Clock /></span><div><h3>Deadline {new Date(job.deadline).toLocaleDateString(undefined, { dateStyle: "long" })}</h3><div className="quote">“{job.deadline_evidence}”</div></div></section>}
    {job.needs_review && <section className="claim unk"><span className="ic"><CircleHelp /></span><div><h3>Open questions</h3>{job.review_reasons.map(x => <p key={x} className="why">{x}</p>)}</div></section>}
  </>);
}

function Fit({ job, matched, missing, resumeName }: { job: Job; matched: string[]; missing: string[]; resumeName?: string }) {
  return (<>
    <section className="panel"><div className="panel-head"><h2>Score breakdown</h2><span className="t3 xs">Weighted score, not a hiring probability</span></div>
      <div className="panel-body bars">{Object.entries(job.score_breakdown).map(([k, v]) => (
        <div className="bar" key={k}><span className="t2" style={{ textTransform: "capitalize" }}>{k}</span><span className="track"><i style={{ width: `${v * 100}%` }} /></span><span className="v">{Math.round(v * 100)}</span></div>))}</div></section>
    <dl className="kv">
      <dt>Skills you have{resumeName ? ` (${resumeName})` : ""}</dt><dd>{matched.length ? matched.join(", ") : "None of the skills ATLAS detected in this posting"}</dd>
      <dt>Asked for, not on file</dt><dd>{missing.length ? missing.join(", ") : "None detected"}</dd>
      <dt>Job family</dt><dd>{job.family ? FAMILY[job.family] : "Not a target family"}</dd>
      <dt>Seniority</dt><dd style={{ textTransform: "capitalize" }}>{job.seniority}</dd>
      <dt>Countries</dt><dd>{job.countries.map(c => COUNTRY[c] ?? c).join(", ") || "Not detected"}</dd>
      <dt>Requisition</dt><dd>{job.requisition_id ?? "Not provided"}</dd>
    </dl>
  </>);
}

function Sources({ job }: { job: Job }) {
  return (<div className="panel" style={{ overflowX: "auto" }}><table className="table"><thead><tr><th>Source</th><th>Dates it reports</th><th>First seen</th><th>Status</th></tr></thead><tbody>
    {job.observations.map(o => { const u = safeUrl(o.url); return <tr key={o.source_id}><td>{u ? <a className="link" href={u} target="_blank" rel="noopener noreferrer">{o.source_id}</a> : o.source_id}</td>
      <td className="t2">{o.raw_dates.map(d => `${d.name} (${d.semantics.replace(/_/g, " ")})`).join("; ") || "none"}</td><td className="num">{fmtTime(o.first_seen_at)}</td>
      <td><span className={`state ${o.active ? "active" : "retired"}`}><i />{o.active ? "Listed" : "No longer listed"}</span></td></tr>; })}
  </tbody></table></div>);
}
