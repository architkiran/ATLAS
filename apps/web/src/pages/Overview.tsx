import { ArrowRight, BadgeCheck, CalendarClock, Radar, ShieldCheck } from "lucide-react";
import type { Bundle } from "../data";
import { COUNTRY, FAMILY, KLASS, ago, fmtTime, isVerified24h } from "../data";
import { JobRow } from "../components/JobRow";
import { go } from "../router";
import { activeResume, resumes } from "../store/resume";
import { rerank } from "../score";
import { Bars, Dial, Empty, SP_COLOR, Stack } from "../ui";
import { Num, Rise } from "../ui/motion";

export function Overview({ b }: { b: Bundle }) {
  const rs = resumes.use(); const r = rs.rerank ? activeResume(rs) : null;
  const c = b.coverage, j = c.jobs;
  const eligible = b.jobs.filter(x => x.eligible);
  const v24 = eligible.filter(isVerified24h);
  const top = eligible.map(x => ({ x, s: rerank(x, r).score })).sort((a, z) => z.s - a.s).slice(0, 7);
  const last = b.runs.pipeline.find(p => p.status === "ok");
  const deadlines = b.jobs.filter(x => x.deadline && +new Date(x.deadline) > Date.now()).sort((a, z) => +new Date(a.deadline!) - +new Date(z.deadline!)).slice(0, 5);
  const share = Math.round(c.top2_platform_share * 100);
  const sponsorAB = (j.eligible_by_sponsorship.A ?? 0) + (j.eligible_by_sponsorship.B ?? 0);
  return (
    <div className="page">
      <Rise i={0}><section className="hero">
        <div>
          <div className="t3 sm row-flex"><span className="live"><i />Live</span> · last run {last ? `${fmtTime(last.finished_at)} ET` : "pending"}</div>
          <div className="hero-figure" style={{ marginTop: 14 }}><Num value={v24.length} /><small>verified in 24h</small></div>
          <h1>{v24.length ? `Eligible roles whose original posting time is proven to be in the last 24 hours.` : `No eligible role has a proven posting time inside the last 24 hours yet.`}</h1>
          <p className="t3">Roles with an unproven time stay out of this count: {j.unverified_new.toLocaleString()} newly discovered roles are in the unverified feed.</p>
          <div className="meta">
            <button className="btn primary" onClick={() => go("jobs")}>Review eligible roles<ArrowRight /></button>
            <span className="pill ok"><ShieldCheck />{sponsorAB} with sponsorship evidence A or B</span>
            <span className="pill"><BadgeCheck />{Math.round(j.timestamp_verified_rate * 100)}% of roles have a verified posting time</span>
          </div>
        </div>
        <Dial jobs={b.jobs.filter(x => x.eligible || x.family)} onPick={x => go(`jobs/${x.id}`)} />
      </section></Rise>

      <Rise i={1} className="metrics" style={{ marginBottom: 16 }}>
        <div className="metric accent"><b><Num value={j.eligible} /></b><span>Eligible open roles</span></div>
        <div className="metric"><b><Num value={j.relevant_open} /></b><span>Relevant roles tracked</span></div>
        <div className="metric"><b><Num value={c.sources.by_state.active ?? 0} /></b><span>Sources monitored</span></div>
        <div className="metric"><b><Num value={j.needs_review} /></b><span>Waiting for review</span></div>
      </Rise>

      <Rise i={2} className="grid cols-main">
        <section className="panel">
          <div className="panel-head"><h2>Act on these first{r ? ` · ranked with ${r.name}` : ""}</h2><a href="#/jobs">All eligible</a></div>
          {top.length ? <div className="list">{top.map(({ x, s }, i) => <JobRow key={x.id} index={i} group="top" job={x} score={s} onSelect={() => go(`jobs/${x.id}`)} />)}</div>
            : <Empty title="Nothing passes every gate yet">Check the review queue, or widen countries and experience in your profile.</Empty>}
        </section>
        <div className="grid" style={{ alignContent: "start" }}>
          <section className="panel"><div className="panel-head"><h2>Sponsorship evidence, eligible roles</h2></div>
            <div className="panel-body"><Stack data={j.eligible_by_sponsorship} colors={SP_COLOR} labels={Object.fromEntries(Object.entries(KLASS).map(([k, v]) => [k, `${k} ${v.split(",")[0]}`]))} /></div></section>
          <section className="panel"><div className="panel-head"><h2>Where the roles are</h2><a href="#/countries">Countries</a></div>
            <div className="panel-body"><Bars data={j.by_country} labels={COUNTRY} /></div></section>
          <section className="panel"><div className="panel-head"><h2>Upcoming deadlines</h2></div>
            <div className="panel-body">{deadlines.length ? deadlines.map(x => <a key={x.id} href={`#/jobs/${x.id}`} className="row-flex" style={{ padding: "6px 0" }}>
              <CalendarClock size={15} className="t3" /><span className="grow ellipsis">{x.title} · <span className="t3">{x.company_name}</span></span>
              <span className="num sm t2">{new Date(x.deadline!).toLocaleDateString(undefined, { month: "short", day: "numeric" })}</span></a>)
              : <p className="t3 sm">No stated deadlines found in current postings. Most employers list roles until filled.</p>}</div></section>
          <section className="panel"><div className="panel-head"><h2>Coverage health</h2><a href="#/sources">Sources</a></div>
            <div className="panel-body">
              <p className="sm t2" style={{ marginBottom: 12 }}><Radar size={14} style={{ verticalAlign: -2 }} /> {share}% of relevant roles come from two platforms{share > 70 ? ", so discovery is pushing toward others" : ""}. {c.sources.stale_3d} sources have not succeeded in 3+ days. Data generated {ago(c.generated_at)}.</p>
              <Bars data={j.by_family} labels={FAMILY} /></div></section>
        </div>
      </Rise>
    </div>
  );
}
