import { useMemo, useState } from "react";
import type { Bundle } from "../data";
import { ago, fmtTime } from "../data";
import { Bars, JobRow, K } from "../components/bits";
import { go } from "../router";

export function Sources({ b }: { b: Bundle }) {
  const [q, setQ] = useState(""); const [state, setState] = useState("all");
  const c = b.coverage.sources, f = b.coverage.frontier;
  const xs = useMemo(() => b.sources.filter(s => (state === "all" || s.state === state) && (!q || `${s.id} ${s.company_name}`.toLowerCase().includes(q.toLowerCase()))), [b.sources, q, state]);
  return (
    <div className="page">
      <div className="page-head"><h1>Sources</h1><span className="sub">Every count below is measured from real runs. A source is only active after a real probe succeeded.</span></div>
      <div className="legend">
        <div><b>{c.registered.toLocaleString()}</b><span>Registered sources</span></div>
        <div><b>{(c.by_state.active ?? 0).toLocaleString()}</b><span>Active</span></div>
        <div><b>{(c.by_method.autonomous_discovery ?? 0).toLocaleString()}</b><span>Found by autonomous discovery</span></div>
        <div><b>{(f.by_status.queued ?? 0).toLocaleString()}</b><span>Candidates waiting in frontier</span></div>
        <div><b>{(f.by_status.rejected ?? 0).toLocaleString()}</b><span>Candidates rejected by probe</span></div>
        <div><b>{c.stale_3d}</b><span>Stale (3+ days)</span></div>
      </div>
      <div className="grid2" style={{ marginBottom: 32 }}>
        <section><h2>Active sources by platform</h2><Bars data={c.active_by_platform ?? {}} /></section>
        <section><h2>Source health</h2><Bars data={c.by_state} /></section>
      </div>
      <h2>Registry</h2>
      <div className="line" style={{ display: "flex", gap: 8, marginBottom: 12, flexWrap: "wrap" }}>
        <input type="search" style={{ maxWidth: 320 }} placeholder="Filter sources" value={q} onChange={e => setQ(e.target.value)} aria-label="Filter sources" />
        <select value={state} onChange={e => setState(e.target.value)} aria-label="State"><option value="all">All states</option>{Object.keys(c.by_state).map(s => <option key={s}>{s}</option>)}</select>
      </div>
      <div style={{ overflowX: "auto" }}><table className="t"><thead><tr><th>Source</th><th>Employer</th><th>State</th><th className="num">Listed</th><th className="num">Relevant</th><th>Last success</th><th>Next check</th><th>Found via</th></tr></thead>
        <tbody>{xs.slice(0, 400).map(s => <tr key={s.id}><td>{s.id}</td><td>{s.company_name ?? "—"}</td><td className={`state-${s.state}`}>{s.state}{s.last_error ? ` (${s.last_error})` : ""}</td>
          <td className="num">{s.jobs_seen}</td><td className="num">{s.relevant_jobs}</td><td>{s.last_success_at ? ago(s.last_success_at) : "never"}</td><td>{fmtTime(s.next_run_at)}</td><td className="muted">{s.discovered_from ?? s.discovery_method}</td></tr>)}</tbody></table></div>
      {xs.length > 400 && <p className="sub">Showing 400 of {xs.length.toLocaleString()}.</p>}
    </div>
  );
}

export function Agents({ b }: { b: Bundle }) {
  const runs = b.runs.pipeline;
  return (
    <div className="page">
      <div className="page-head"><h1>Pipeline runs</h1><span className="sub">Real run records only. Times in ET.</span></div>
      {!runs.length && <p className="empty">No runs recorded yet. The first scheduled run writes here.</p>}
      <div style={{ overflowX: "auto" }}><table className="t"><thead><tr><th>Run</th><th>Scheduled</th><th>Started</th><th>Duration</th><th className="num">Sources ok / tried</th><th className="num">Fetched</th><th className="num">Relevant</th><th className="num">New</th><th className="num">Discovered</th><th className="num">Validated ok</th><th>Failures</th></tr></thead>
        <tbody>{runs.map(r => { const s = r.stats as Record<string, number & Record<string, number>>; const dur = r.finished_at ? Math.round((+new Date(r.finished_at) - +new Date(r.started_at)) / 60000) : null;
          return <tr key={r.id}><td>#{r.id} {r.kind}</td><td className="muted">{r.scheduled_for ?? "—"}</td><td>{fmtTime(r.started_at)}</td><td>{dur === null ? r.status : `${dur} min`}</td>
            <td className="num">{s.sources_ok ?? 0} / {s.sources_attempted ?? 0}</td><td className="num">{(s.fetched ?? 0).toLocaleString()}</td><td className="num">{s.prefiltered ?? 0}</td><td className="num">{s.new_jobs ?? 0}</td>
            <td className="num">{s.frontier_added ?? 0}</td><td className="num">{s.validated_ok ?? 0} / {s.validated ?? 0}</td><td className="muted">{Object.entries(s.failures ?? {}).map(([k, v]) => `${k} ${v}`).join(", ") || "none"}</td></tr>; })}</tbody></table></div>
    </div>
  );
}

export function Review({ b }: { b: Bundle }) {
  const xs = b.jobs.filter(j => j.needs_review);
  const reasons: Record<string, number> = {};
  xs.forEach(j => j.review_reasons.forEach(r => { reasons[r] = (reasons[r] ?? 0) + 1; }));
  return (
    <div className="page">
      <div className="page-head"><h1>Review queue</h1><span className="sub">Roles ATLAS could not decide on. They stay out of the eligible feed until resolved.</span></div>
      <section className="section"><h2>Why roles are waiting</h2><Bars data={reasons} /></section>
      <div className="ledger">{xs.slice(0, 300).map(j => <JobRow key={j.id} job={j} onSelect={() => go(`jobs/${j.id}`)} />)}</div>
      {!xs.length && <p className="empty">Nothing waiting for review.</p>}
    </div>
  );
}

export function Employers({ b }: { b: Bundle }) {
  const [q, setQ] = useState("");
  const rows = useMemo(() => {
    const m = new Map<string, { name: string; open: number; eligible: number; best: string; countries: Set<string> }>();
    for (const j of b.jobs) {
      const e = m.get(j.company_name) ?? { name: j.company_name, open: 0, eligible: 0, best: "E", countries: new Set<string>() };
      e.open++; if (j.eligible) e.eligible++; if (j.sponsorship_class < e.best) e.best = j.sponsorship_class; j.countries.forEach(c => e.countries.add(c)); m.set(j.company_name, e);
    }
    return [...m.values()].filter(e => !q || e.name.toLowerCase().includes(q.toLowerCase())).sort((a, c) => c.eligible - a.eligible || c.open - a.open);
  }, [b.jobs, q]);
  return (
    <div className="page">
      <div className="page-head"><h1>Employers</h1><span className="sub">{rows.length.toLocaleString()} employers with relevant open roles. Best evidence shown is per role; employer history never confirms a specific role.</span></div>
      <input type="search" style={{ maxWidth: 320, marginBottom: 12 }} placeholder="Find an employer" value={q} onChange={e => setQ(e.target.value)} aria-label="Find an employer" />
      <table className="t"><thead><tr><th>Employer</th><th className="num">Relevant open</th><th className="num">Eligible</th><th>Best sponsorship evidence</th><th>Countries</th></tr></thead>
        <tbody>{rows.slice(0, 400).map(e => <tr key={e.name}><td>{e.name}</td><td className="num">{e.open}</td><td className="num">{e.eligible}</td><td><K k={e.best as "A"} /></td><td>{[...e.countries].join(", ")}</td></tr>)}</tbody></table>
    </div>
  );
}
