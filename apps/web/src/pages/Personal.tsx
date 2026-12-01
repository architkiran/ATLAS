import { useState } from "react";
import { DATA_URL } from "../data";
import { STAGES, useTracker } from "../tracker";

export function Applications() {
  const { all, setStage, setNotes } = useTracker();
  const [view, setView] = useState<"board" | "table">("board");
  const apps = Object.values(all);
  return (
    <div className="page">
      <div className="page-head"><h1>Applications</h1>
        <div className="seg" role="group" aria-label="View"><button aria-pressed={view === "board"} onClick={() => setView("board")}>Board</button><button aria-pressed={view === "table"} onClick={() => setView("table")}>Table</button></div></div>
      <p className="sub" style={{ marginTop: -12, marginBottom: 20 }}>Saved in this browser only. ATLAS never applies for you.</p>
      {!apps.length && <p className="empty">Nothing tracked yet. Open any role and choose a stage to start tracking it.</p>}
      {apps.length > 0 && view === "board" && <div className="kanban">{STAGES.map(s => { const xs = apps.filter(a => a.stage === s); return (
        <div className="col" key={s}><h3><span>{s}</span><span className="muted">{xs.length}</span></h3>
          {xs.map(a => <div className="card" key={a.id}><a href={`#/jobs/${a.id}`}><b>{a.title}</b></a><div className="muted">{a.company}</div>
            <select aria-label="Stage" value={a.stage} onChange={e => setStage(a.id, e.target.value)} style={{ marginTop: 6, width: "100%" }}>{STAGES.map(x => <option key={x}>{x}</option>)}</select></div>)}
        </div>); })}</div>}
      {apps.length > 0 && view === "table" && <table className="t"><thead><tr><th>Role</th><th>Employer</th><th>Stage</th><th>Updated</th><th>Notes</th></tr></thead><tbody>
        {apps.sort((a, b) => b.updated.localeCompare(a.updated)).map(a => <tr key={a.id}><td><a href={`#/jobs/${a.id}`}>{a.title}</a></td><td>{a.company}</td>
          <td><select aria-label="Stage" value={a.stage} onChange={e => setStage(a.id, e.target.value)}>{STAGES.map(x => <option key={x}>{x}</option>)}</select></td>
          <td>{new Date(a.updated).toLocaleDateString()}</td><td><input aria-label="Notes" defaultValue={a.notes} onBlur={e => setNotes(a.id, e.target.value)} style={{ width: "100%" }} /></td></tr>)}</tbody></table>}
    </div>
  );
}

export function Settings({ theme, setTheme }: { theme: string; setTheme: (t: string) => void }) {
  return (
    <div className="page">
      <div className="page-head"><h1>Settings</h1></div>
      <dl className="facts" style={{ maxWidth: 720 }}>
        <dt>Theme</dt><dd><div className="seg" role="group" aria-label="Theme">{["light", "dark", "system"].map(t => <button key={t} aria-pressed={theme === t} onClick={() => setTheme(t)}>{t}</button>)}</div></dd>
        <dt>Data source</dt><dd>{DATA_URL}</dd>
        <dt>Profile and weights</dt><dd>Edited in your private <code>config/profile.yaml</code> (or the <code>ATLAS_PROFILE_YAML</code> repository secret). Changes apply on the next pipeline run.</dd>
        <dt>Schedule</dt><dd>8, 11, 2, 5 and 8 o’clock ET (one hour later during daylight time). GitHub may delay scheduled runs; the Runs page shows actual times.</dd>
        <dt>Export your data</dt><dd><button className="btn" onClick={() => { const blob = new Blob([localStorage.getItem("atlas.applications.v1") ?? "{}"], { type: "application/json" });
          const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "atlas-applications.json"; a.click(); }}>Download application tracker</button></dd>
        <dt>Delete local data</dt><dd><button className="btn" onClick={() => { if (confirm("Delete all tracked applications from this browser?")) { localStorage.removeItem("atlas.applications.v1"); location.reload(); } }}>Delete tracked applications</button></dd>
      </dl>
    </div>
  );
}
