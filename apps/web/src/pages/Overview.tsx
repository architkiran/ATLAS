import type { Bundle } from "../data";
import { COUNTRY, FAMILY, KLASS, ago, fmtTime, isVerified24h } from "../data";
import { Bars, JobRow } from "../components/bits";
import { go } from "../router";

export function Overview({ b }: { b: Bundle }) {
  const c = b.coverage, j = c.jobs;
  const last = b.runs.pipeline.find(r => r.status === "ok");
  const top = b.jobs.filter(x => x.eligible).slice(0, 8);
  const share = Math.round(c.top2_platform_share * 100);
  const topPlatforms = Object.entries(c.relevant_jobs_by_platform).sort((a, b) => b[1] - a[1]).slice(0, 2).map(e => e[0]).join(" and ");
  return (
    <div className="page">
      <div className="page-head">
        <h1>Today’s survey</h1>
        <span className="sub">Last successful run {last ? `${fmtTime(last.finished_at)} ET (${ago(last.finished_at)})` : "none yet"}</span>
      </div>
      <div className="legend" aria-label="Measured counts">
        <div><b>{b.jobs.filter(x => x.eligible && isVerified24h(x)).length}</b><span>Eligible, verified posted in last 24h</span></div>
        <div><b>{j.eligible_by_sponsorship.A ?? 0} / {j.eligible_by_sponsorship.B ?? 0}</b><span>Eligible with sponsorship A / B</span></div>
        <div><b>{j.unverified_new}</b><span>New, posting time unverified</span></div>
        <div><b>{j.eligible}</b><span>Eligible open roles</span></div>
        <div><b>{c.sources.by_state.active ?? 0}</b><span>Sources monitored</span></div>
        <div><b>{j.needs_review}</b><span>Awaiting review</span></div>
      </div>
      <div className="grid2">
        <section className="section">
          <h2>Highest ranked eligible roles</h2>
          {top.length ? <div className="ledger">{top.map(x => <JobRow key={x.id} job={x} onSelect={() => go(`jobs/${x.id}`)} />)}</div>
            : <p className="empty">No role passes every gate yet. Check the review queue, or widen countries and experience in Settings.</p>}
        </section>
        <div>
          <section className="section"><h2>Relevant open roles by country</h2><Bars data={j.by_country} labels={COUNTRY} /></section>
          <section className="section"><h2>Eligible roles by sponsorship evidence</h2><Bars data={j.eligible_by_sponsorship} labels={KLASS} /></section>
          <section className="section"><h2>Job families</h2><Bars data={j.by_family} labels={FAMILY} /></section>
          <section className="section">
            <h2>Coverage health</h2>
            <p className="sub" style={{ marginTop: 0 }}>{share}% of relevant roles come from {topPlatforms || "no platform yet"}.{share > 70 ? " Coverage is concentrated; discovery is prioritising other platforms." : ""}
              {" "}{Math.round(j.timestamp_verified_rate * 100)}% of roles have a verified original posting time. {c.sources.stale_3d} sources have not succeeded in 3+ days.</p>
            <Bars data={c.relevant_jobs_by_platform} />
          </section>
        </div>
      </div>
    </div>
  );
}
