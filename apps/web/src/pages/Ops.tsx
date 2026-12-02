import { useMemo, useState } from "react";
import { Plus, Radar } from "lucide-react";
import type { Bundle } from "../data";
import { ISSUE_URL, ago, fmtTime } from "../data";
import { JobRow } from "../components/JobRow";
import { go } from "../router";
import { Bars, Empty, Stack } from "../ui";

const PLAT_COLORS: Record<string, string> = { greenhouse: "#3CC9AC", smartrecruiters: "#E2B04A", lever: "#8FA7B3", ashby: "#C792EA", workable: "#E26B52", recruitee: "#7FB2F0",
  workday: "#9CCC65", teamtailor: "#F48FB1", personio: "#80CBC4", weworkremotely: "#FFB74D", remotive: "#A1887F", jsonld: "#B0BEC5" };

export function Sources({ b }: { b: Bundle }) {
  const [q, setQ] = useState(""); const [state, setState] = useState("all"); const [url, setUrl] = useState("");
  const c = b.coverage.sources, f = b.coverage.frontier;
  const xs = useMemo(() => b.sources.filter(s => (state === "all" || s.state === state) && (!q || `${s.id} ${s.company_name ?? ""}`.toLowerCase().includes(q.toLowerCase()))), [b.sources, q, state]);
  const share = Math.round(b.coverage.top2_platform_share * 100);
  return (
    <div className="page">
      <div className="page-head"><div><h1>Sources</h1><p>Every source here was found automatically or submitted by you, then activated only after a real probe of the employer's own endpoint. Counts are measured, not estimated.</p></div></div>
      <div className="metrics" style={{ marginBottom: 16 }}>
        <div className="metric accent"><b>{(c.by_state.active ?? 0).toLocaleString()}</b><span>Active sources</span></div>
        <div className="metric"><b>{(c.by_method.autonomous_discovery ?? 0).toLocaleString()}</b><span>Found by discovery</span></div>
        <div className="metric"><b>{(f.by_status.queued ?? 0).toLocaleString()}</b><span>Candidates in the frontier</span></div>
        <div className="metric"><b>{(f.by_status.rejected ?? 0).toLocaleString()}</b><span>Rejected by probe</span></div>
      </div>
      <div className="grid cols-3" style={{ marginBottom: 16 }}>
        <section className="panel"><div className="panel-head"><h2>Relevant roles by platform</h2></div><div className="panel-body">
          <Stack data={b.coverage.relevant_jobs_by_platform} colors={PLAT_COLORS} />
          <p className="t3 xs" style={{ marginTop: 10 }}>{share}% from the top two platforms.{share > 70 ? " That is concentrated; discovery spreads its validation budget across platforms." : ""}</p></div></section>
        <section className="panel"><div className="panel-head"><h2>Active sources by platform</h2></div><div className="panel-body"><Bars data={c.active_by_platform ?? {}} colors={PLAT_COLORS} /></div></section>
        <section className="panel"><div className="panel-head"><h2>Add a source</h2></div><div className="panel-body" style={{ display: "grid", gap: 10 }}>
          <p className="t3 sm">Paste a careers page or ATS link. It opens a GitHub issue in your repository; the next run validates it. Only issues you open are read.</p>
          <input className="input" placeholder="https://jobs.lever.co/company" value={url} onChange={e => setUrl(e.target.value)} aria-label="Source URL" />
          <a className="btn primary" href={ISSUE_URL(url)} target="_blank" rel="noopener noreferrer" aria-disabled={!url}><Plus />Submit source</a></div></section>
      </div>
      <section className="panel">
        <div className="panel-head"><h2>Registry</h2><div className="row-flex">
          <input className="input" placeholder="Filter" value={q} onChange={e => setQ(e.target.value)} aria-label="Filter sources" />
          <select className="input" value={state} onChange={e => setState(e.target.value)} aria-label="State"><option value="all">All states</option>{Object.keys(c.by_state).map(s => <option key={s}>{s}</option>)}</select></div></div>
        <div style={{ overflowX: "auto", maxHeight: 560 }}><table className="table"><thead><tr><th>Source</th><th>Employer</th><th>State</th><th className="r">Listed</th><th className="r">Relevant</th><th>Last success</th><th>Next check</th><th>Found via</th></tr></thead>
          <tbody>{xs.slice(0, 500).map(s => <tr key={s.id}><td>{s.id}</td><td>{s.company_name ?? "–"}</td><td><span className={`state ${s.state}`}><i />{s.state}{s.last_error ? ` · ${s.last_error}` : ""}</span></td>
            <td className="r">{s.jobs_seen.toLocaleString()}</td><td className="r">{s.relevant_jobs}</td><td>{s.last_success_at ? ago(s.last_success_at) : "never"}</td><td className="num">{fmtTime(s.next_run_at)}</td>
            <td className="t3 xs ellipsis" style={{ maxWidth: 220 }}>{s.discovered_from ?? s.discovery_method}</td></tr>)}</tbody></table></div>
      </section>
    </div>
  );
}

export function Pipeline({ b }: { b: Bundle }) {
  const runs = b.runs.pipeline;
  const max = Math.max(1, ...runs.map(r => Number((r.stats as Record<string, number>).fetched ?? 0)));
  return (
    <div className="page">
      <div className="page-head"><div><h1>Pipeline</h1><p>Real run records from GitHub Actions. Scheduled runs may start late; scheduled and actual times are both shown. Times in ET.</p></div></div>
      {!runs.length && <Empty icon={<Radar />} title="No runs yet" />}
      <section className="panel" style={{ overflowX: "auto" }}><table className="table"><thead><tr><th>Run</th><th>Schedule</th><th>Started</th><th>Duration</th><th style={{ width: 200 }}>Postings fetched</th>
        <th className="r">Sources ok</th><th className="r">Relevant</th><th className="r">New</th><th className="r">Probed ok</th><th>Problems</th></tr></thead>
        <tbody>{runs.map(r => { const s = r.stats as Record<string, number & Record<string, number>>; const dur = r.finished_at ? Math.round((+new Date(r.finished_at) - +new Date(r.started_at)) / 60000) : null;
          return <tr key={r.id}><td>#{r.id}</td><td className="t3 xs">{r.scheduled_for === "manual" ? "manual" : r.scheduled_for ?? "–"}</td><td className="num">{fmtTime(r.started_at)}</td>
            <td>{dur === null ? <span className="pill">{r.status}</span> : `${dur} min`}</td>
            <td><div className="bar" style={{ gridTemplateColumns: "1fr 54px" }}><span className="track"><i style={{ width: `${(Number(s.fetched ?? 0) / max) * 100}%` }} /></span><span className="v">{Number(s.fetched ?? 0).toLocaleString()}</span></div></td>
            <td className="r">{s.sources_ok ?? 0}/{s.sources_attempted ?? 0}</td><td className="r">{s.prefiltered ?? 0}</td><td className="r">{s.new_jobs ?? 0}</td><td className="r">{s.validated_ok ?? 0}/{s.validated ?? 0}</td>
            <td className="t3 xs">{Object.entries(s.failures ?? {}).map(([k, v]) => `${k.replace("_", " ")} ${v}`).join(", ") || "none"}</td></tr>; })}</tbody></table></section>
    </div>
  );
}

export function Review({ b }: { b: Bundle }) {
  const [reason, setReason] = useState<string | null>(null);
  const xs = b.jobs.filter(j => j.needs_review);
  const reasons: Record<string, number> = {}; xs.forEach(j => j.review_reasons.forEach(r => { reasons[r] = (reasons[r] ?? 0) + 1; }));
  const shown = xs.filter(j => !reason || j.review_reasons.includes(reason)).slice(0, 300);
  return (
    <div className="page">
      <div className="page-head"><div><h1>Review queue</h1><p>Roles ATLAS could not decide on. They stay out of the eligible feed until the evidence is clear. Missing descriptions fill in as detail fetches catch up.</p></div></div>
      <div className="grid cols-main">
        <section className="panel">{shown.length ? <div className="list">{shown.map((j, i) => <JobRow key={j.id} index={i} job={j} onSelect={() => go(`jobs/${j.id}`)} />)}</div> : <Empty title="Nothing waiting" />}</section>
        <section className="panel" style={{ alignSelf: "start" }}><div className="panel-head"><h2>Why roles are waiting</h2>{reason && <button className="btn ghost" onClick={() => setReason(null)}>Clear</button>}</div>
          <div className="panel-body">{Object.entries(reasons).sort((a, z) => z[1] - a[1]).map(([k, v]) => (
            <button key={k} className="row-flex" style={{ width: "100%", background: "none", border: 0, padding: "7px 0", textAlign: "left", color: "inherit", opacity: !reason || reason === k ? 1 : .5 }} onClick={() => setReason(k)}>
              <span className="grow sm">{k}</span><span className="num t3 sm">{v}</span></button>))}</div></section>
      </div>
    </div>
  );
}
