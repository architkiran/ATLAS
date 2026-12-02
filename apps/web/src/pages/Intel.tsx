import { useMemo, useState } from "react";
import { AlertTriangle, BadgeCheck, CircleHelp, ExternalLink, Landmark } from "lucide-react";
import type { Bundle, Job, Klass } from "../data";
import { COUNTRY, FAMILY, FRESH, KLASS, fmtTime, safeUrl } from "../data";
import { JobRow } from "../components/JobRow";
import { go } from "../router";
import { Bars, Empty, Monogram, SP_COLOR, Seg, Sp, Stack } from "../ui";
import { Num } from "../ui/motion";

const REG_NAME: Record<string, string> = { uk_sponsor_register: "UK register of licensed sponsors (Skilled Worker)", us_h1b_recent: "USCIS H-1B approvals, last 3 fiscal years",
  us_h1b_historical: "USCIS H-1B approvals, older fiscal years", ca_lmia_recent: "Canada positive LMIA employers" };
const REG_COUNTRY: Record<string, string> = { uk_sponsor_register: "GB", us_h1b_recent: "US", us_h1b_historical: "US", ca_lmia_recent: "CA" };

export function Countries({ b, code }: { b: Bundle; code?: string }) {
  const c = ["US", "CA", "GB", "AU"].includes(code ?? "") ? code! : "US";
  const jobs = b.jobs.filter(j => j.countries.includes(c));
  const elig = jobs.filter(j => j.eligible);
  const info = b.countries?.rules?.[c];
  const regs = Object.entries(b.countries?.registers ?? {}).filter(([k]) => REG_COUNTRY[k] === c);
  const spons: Record<string, number> = {}; elig.forEach(j => { spons[j.sponsorship_class] = (spons[j.sponsorship_class] ?? 0) + 1; });
  const emp: Record<string, number> = {}; elig.forEach(j => { emp[j.company_name] = (emp[j.company_name] ?? 0) + 1; });
  return (
    <div className="page">
      <div className="page-head"><div><h1>{COUNTRY[c]}</h1><p>{info?.route_summary ?? "Route summary appears after the next pipeline run."}</p></div>
        <Seg id="country" label="Country" value={c} onChange={k => go(`countries/${k}`)} options={["US", "CA", "GB", "AU"].map(k => [k, COUNTRY[k], b.jobs.filter(j => j.countries.includes(k) && j.eligible).length] as const)} /></div>
      <div className="metrics" style={{ marginBottom: 16 }}>
        <div className="metric accent"><b><Num value={elig.length} /></b><span>Eligible roles</span></div>
        <div className="metric"><b><Num value={jobs.length} /></b><span>Relevant roles</span></div>
        <div className="metric"><b><Num value={elig.filter(j => "AB".includes(j.sponsorship_class)).length} /></b><span>Eligible with A or B evidence</span></div>
        <div className="metric"><b><Num value={new Set(jobs.map(j => j.company_name)).size} /></b><span>Employers hiring</span></div>
      </div>
      <div className="grid cols-main">
        <section className="panel"><div className="panel-head"><h2>Visa rules that matter here</h2><span className="t3 xs">Not legal advice. Confirm with your DSO or an adviser.</span></div>
          <div className="panel-body"><div className="timeline">{(info?.rules ?? []).map(r => (
            <div key={r.key} className={`tl-item${r.status === "current" ? "" : " muted"}`}>
              <div className="row-flex" style={{ marginBottom: 4 }}>{r.status === "contested" ? <span className="pill bad"><AlertTriangle />Contested</span> : r.status === "unverified" ? <span className="pill"><CircleHelp />Unverified</span> : <span className="pill ok"><BadgeCheck />Current</span>}
                {r.effective_from && <span className="t3 xs">Effective {r.effective_from}</span>}</div>
              <p className="t2">{r.summary}</p>
              <p className="t3 xs" style={{ marginTop: 4 }}>Last verified {r.last_verified} · review by {r.review_by} · {safeUrl(r.source) && <a className="link" href={safeUrl(r.source)} target="_blank" rel="noopener noreferrer">source <ExternalLink size={11} /></a>}</p>
            </div>))}{!info && <p className="t3 sm">Rules load from the next pipeline export.</p>}</div></div></section>
        <div className="grid" style={{ alignContent: "start" }}>
          <section className="panel"><div className="panel-head"><h2>Official sponsor data</h2></div><div className="panel-body">
            {regs.length ? regs.map(([k, v]) => <div key={k} style={{ padding: "6px 0" }}><div className="row-flex"><Landmark size={15} className="t3" /><b className="sm">{REG_NAME[k] ?? k}</b></div>
              <p className="t3 xs" style={{ marginLeft: 23 }}>{v.employers.toLocaleString()} employers · {(v.version.match(/\d{4}-\d{2}-\d{2}/)?.[0] ? `register dated ${v.version.match(/\d{4}-\d{2}-\d{2}/)![0]}` : v.version)} · retrieved {fmtTime(v.retrieved_at)} ET</p></div>)
              : <p className="t3 sm">{c === "AU" ? "Australia publishes no named sponsor list, so roles here rely on posting text." : c === "CA" ? "Current Canadian LMIA employer files have not been located yet." : "No register loaded yet."}</p>}</div></section>
          <section className="panel"><div className="panel-head"><h2>Sponsorship evidence, eligible roles</h2></div><div className="panel-body"><Stack data={spons} colors={SP_COLOR} /></div></section>
          <section className="panel"><div className="panel-head"><h2>Most eligible roles</h2></div><div className="panel-body"><Bars data={Object.fromEntries(Object.entries(emp).sort((a, z) => z[1] - a[1]).slice(0, 8))} /></div></section>
        </div>
      </div>
      <section className="panel" style={{ marginTop: 16 }}><div className="panel-head"><h2>Eligible roles in {COUNTRY[c]}</h2></div>
        {elig.length ? <div className="list">{elig.slice(0, 30).map((j, i) => <JobRow key={j.id} index={i} job={j} onSelect={() => go(`jobs/${j.id}`)} />)}</div> : <Empty title="No eligible roles here yet" />}</section>
    </div>
  );
}

export function Employers({ b, name }: { b: Bundle; name?: string }) {
  const [q, setQ] = useState("");
  const rows = useMemo(() => {
    const m = new Map<string, { name: string; jobs: Job[]; eligible: number; best: Klass; countries: Set<string> }>();
    for (const j of b.jobs) {
      const e = m.get(j.company_name) ?? { name: j.company_name, jobs: [], eligible: 0, best: "E" as Klass, countries: new Set<string>() };
      e.jobs.push(j); if (j.eligible) e.eligible++; if (j.sponsorship_class < e.best) e.best = j.sponsorship_class; j.countries.forEach(c => e.countries.add(c)); m.set(j.company_name, e);
    }
    return [...m.values()].filter(e => !q || e.name.toLowerCase().includes(q.toLowerCase())).sort((a, z) => z.eligible - a.eligible || z.jobs.length - a.jobs.length);
  }, [b.jobs, q]);
  const sel = rows.find(r => r.name === name) ?? (name ? undefined : rows[0]);
  const srcs = sel ? b.sources.filter(s => sel.jobs.some(j => j.observations.some(o => o.source_id === s.id))) : [];
  return (
    <div className="workspace">
      <div className="pane"><div className="toolbar"><h1 style={{ fontSize: 22 }}>Employers</h1>
        <input className="input" placeholder="Find an employer" value={q} onChange={e => setQ(e.target.value)} aria-label="Find an employer" />
        <span className="t3 xs">{rows.length.toLocaleString()} employers with relevant open roles</span></div>
        <div className="list">{rows.slice(0, 300).map(e => (
          <button key={e.name} className="job" aria-selected={e.name === sel?.name} onClick={() => go(`employers/${encodeURIComponent(e.name)}`)}>
            <Monogram name={e.name} /><span style={{ minWidth: 0 }}><div className="title ellipsis">{e.name}</div><div className="sub">{e.jobs.length} relevant · {e.eligible} eligible · {[...e.countries].filter(c => c !== "OTHER").join(", ") || "elsewhere"}</div></span>
            <Sp k={e.best} /></button>))}</div></div>
      <div className="pane">{sel ? (<div>
        <header className="detail-head" style={{ paddingBottom: 18 }}><div className="row-flex" style={{ gap: 12 }}><Monogram name={sel.name} lg /><div><h1>{sel.name}</h1>
          <div className="t3 sm">{sel.jobs.length} relevant open roles · {sel.eligible} eligible · monitored through {srcs.map(s => s.platform).filter((v, i, a) => a.indexOf(v) === i).join(", ") || "imported listings"}</div></div></div></header>
        <div className="detail-body">
          <section className="panel"><div className="panel-head"><h2>Sponsorship evidence by role</h2><span className="t3 xs">Employer history never confirms a role</span></div>
            <div className="panel-body"><Stack data={sel.jobs.reduce((acc, j) => ({ ...acc, [j.sponsorship_class]: (acc[j.sponsorship_class] ?? 0) + 1 }), {} as Record<string, number>)} colors={SP_COLOR} labels={KLASS} /></div></section>
          <section className="panel"><div className="panel-head"><h2>Open roles</h2></div><div className="list">{sel.jobs.map((j, i) => <JobRow key={j.id} index={i} job={j} onSelect={() => go(`jobs/${j.id}`)} />)}</div></section>
          <section className="panel"><div className="panel-head"><h2>Monitoring</h2></div><table className="table"><thead><tr><th>Source</th><th>State</th><th className="r">Listed</th><th>Last success</th></tr></thead>
            <tbody>{srcs.map(s => <tr key={s.id}><td>{s.id}</td><td><span className={`state ${s.state}`}><i />{s.state}</span></td><td className="r">{s.jobs_seen}</td><td className="num">{fmtTime(s.last_success_at)}</td></tr>)}</tbody></table></section>
        </div></div>) : <Empty title="Employer not found" />}</div>
    </div>
  );
}

type ClaimKind = "posting" | "sponsorship" | "experience";
export function Evidence({ b }: { b: Bundle }) {
  const [kind, setKind] = useState<ClaimKind>("sponsorship");
  const [val, setVal] = useState("all");
  const rows = useMemo(() => b.jobs.filter(j => j.family).map(j => ({ j, v: kind === "posting" ? j.freshness_class : kind === "sponsorship" ? j.sponsorship_class
    : j.required_years === null ? "unknown" : j.required_years <= 2 ? "0-2 years" : "3+ years" })), [b.jobs, kind]);
  const counts: Record<string, number> = {}; rows.forEach(r => { counts[r.v] = (counts[r.v] ?? 0) + 1; });
  const labels: Record<string, string> | undefined = kind === "posting" ? FRESH : kind === "sponsorship" ? (KLASS as Record<string, string>) : undefined;
  const shown = rows.filter(r => val === "all" || r.v === val).slice(0, 200);
  return (
    <div className="page">
      <div className="page-head"><div><h1>Evidence</h1><p>Every claim ATLAS makes about a role, and how it is known. Browse by claim type, then open a role to see the source text.</p></div>
        <Seg id="evkind" label="Evidence kind" value={kind} onChange={k => { setKind(k); setVal("all"); }} options={[["sponsorship", "Sponsorship"], ["posting", "Posting time"], ["experience", "Experience"]] as const} /></div>
      <div className="grid cols-main">
        <section className="panel" style={{ overflowX: "auto" }}><table className="table"><thead><tr><th>Role</th><th>Claim</th><th>Basis</th></tr></thead><tbody>
          {shown.map(({ j, v }) => <tr key={j.id} style={{ cursor: "pointer" }} onClick={() => go(`jobs/${j.id}`)}><td><div style={{ fontWeight: 550 }}>{j.title}</div><div className="t3 xs">{j.company_name}</div></td>
            <td>{kind === "sponsorship" ? <span className="row-flex"><Sp k={j.sponsorship_class} />{KLASS[j.sponsorship_class]}</span> : (labels?.[v] ?? v)}</td>
            <td className="t2 xs" style={{ maxWidth: 420 }}>{kind === "sponsorship" ? (j.sponsorship_excerpt[0]?.excerpt ? `“${j.sponsorship_excerpt[0].excerpt.slice(0, 160)}”` : j.sponsorship_signal)
              : kind === "posting" ? j.freshness_reason : j.experience_evidence[0] ? `“${j.experience_evidence[0].slice(0, 160)}”` : "No explicit requirement found"}</td></tr>)}</tbody></table></section>
        <section className="panel" style={{ alignSelf: "start" }}><div className="panel-head"><h2>Distribution</h2>{val !== "all" && <button className="btn ghost" onClick={() => setVal("all")}>Show all</button>}</div>
          <div className="panel-body">{Object.entries(counts).sort((a, z) => z[1] - a[1]).map(([k, n]) => (
            <button key={k} className="bar" style={{ width: "100%", background: "none", border: 0, padding: "3px 0", color: "inherit", opacity: val === "all" || val === k ? 1 : .45 }} onClick={() => setVal(k)}>
              <span className="ellipsis t2" style={{ textAlign: "left" }}>{labels?.[k] ?? k}</span><span className="track"><i style={{ width: `${(n / rows.length) * 100}%`, background: kind === "sponsorship" ? SP_COLOR[k as Klass] : undefined }} /></span><span className="v">{n}</span></button>))}
            <p className="t3 xs" style={{ marginTop: 12 }}>Accuracy is measured against a labelled sample: see docs/ACCURACY_REPORT.md in the repository.</p></div></section>
      </div>
    </div>
  );
}
export { FAMILY };
