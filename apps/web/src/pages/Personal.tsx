import { useMemo, useState } from "react";
import { Bell, Download, FileUp, Lock, Sparkles, Trash2 } from "lucide-react";
import type { Bundle } from "../data";
import { DATA_URL, lock } from "../data";
import { STAGES, moveApp, patchApp, tracker, type Stage } from "../store/tracker";
import { extractSkills, readFile, resumes, type Resume as R } from "../store/resume";
import { seen } from "../store/seen";
import { Empty, Seg } from "../ui";
import { AnimatePresence, motion } from "motion/react";
import { spring } from "../ui/motion";

export function Applications() {
  const all = tracker.use();
  const [view, setView] = useState<"board" | "table" | "timeline">("board");
  const [over, setOver] = useState<string | null>(null);
  const apps = Object.values(all).sort((a, z) => z.updated.localeCompare(a.updated));
  const active = STAGES.filter(s => !["rejected", "withdrawn", "closed"].includes(s));
  return (
    <div className="page" style={{ maxWidth: "none" }}>
      <div className="page-head"><div><h1>Applications</h1><p>Saved in this browser only. ATLAS never applies for you. Drag cards between stages.</p></div>
        <Seg id="appview" label="View" value={view} onChange={setView} options={[["board", "Board"], ["table", "Table"], ["timeline", "Timeline"]] as const} /></div>
      {!apps.length && <Empty title="Nothing tracked yet">Open any role and pick a stage to start tracking it.</Empty>}
      {apps.length > 0 && view === "board" && <div className="board">{[...active, "rejected" as Stage, "withdrawn" as Stage].map(s => { const xs = apps.filter(a => a.stage === s); return (
        <div key={s} className={`lane${over === s ? " over" : ""}`} onDragOver={e => { e.preventDefault(); setOver(s); }} onDragLeave={() => setOver(null)}
          onDrop={e => { e.preventDefault(); setOver(null); const id = e.dataTransfer.getData("text/plain"); if (id) moveApp(id, s); }}>
          <h3><span>{s}</span><span className="num t4">{xs.length}</span></h3>
          <AnimatePresence initial={false}>{xs.map(a => <motion.div key={a.id} layout layoutId={`app-${a.id}`} transition={spring} initial={{ opacity: 0, scale: .96 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: .96 }}>
            <div className="card" draggable onDragStart={e => e.dataTransfer.setData("text/plain", a.id)}>
            <a className="title" href={`#/jobs/${a.id}`}>{a.title}</a><div className="t3 xs">{a.company}</div>
            {a.followUp && <div className="pill brass" style={{ marginTop: 6 }}>Follow up {new Date(a.followUp).toLocaleDateString()}</div>}</div></motion.div>)}</AnimatePresence>
        </div>); })}</div>}
      {apps.length > 0 && view === "table" && <section className="panel" style={{ overflowX: "auto" }}><table className="table"><thead><tr><th>Role</th><th>Stage</th><th>Follow up</th><th>Contact</th><th>Resume used</th><th>Notes</th></tr></thead><tbody>
        {apps.map(a => <tr key={a.id}><td><a href={`#/jobs/${a.id}`} style={{ fontWeight: 550 }}>{a.title}</a><div className="t3 xs">{a.company}</div></td>
          <td><select className="input" aria-label="Stage" value={a.stage} onChange={e => moveApp(a.id, e.target.value as Stage)}>{STAGES.map(x => <option key={x}>{x}</option>)}</select></td>
          <td><input className="input" type="date" aria-label="Follow-up date" value={a.followUp ?? ""} onChange={e => patchApp(a.id, { followUp: e.target.value || null })} /></td>
          <td><input className="input" aria-label="Contact" defaultValue={a.contact} placeholder="Name or email" onBlur={e => patchApp(a.id, { contact: e.target.value })} /></td>
          <td><input className="input" aria-label="Resume version" defaultValue={a.resume} placeholder="e.g. DA v3" onBlur={e => patchApp(a.id, { resume: e.target.value })} /></td>
          <td style={{ minWidth: 220 }}><input className="input" style={{ width: "100%" }} aria-label="Notes" defaultValue={a.notes} onBlur={e => patchApp(a.id, { notes: e.target.value })} /></td></tr>)}</tbody></table></section>}
      {apps.length > 0 && view === "timeline" && <section className="panel"><div className="panel-body" style={{ paddingTop: 16 }}><div className="timeline">
        {apps.flatMap(a => a.history.map(h => ({ a, h }))).sort((x, y) => y.h.at.localeCompare(x.h.at)).slice(0, 120).map(({ a, h }, i) =>
          <div key={i} className="tl-item"><div className="sm"><b style={{ textTransform: "capitalize" }}>{h.stage}</b> · {a.title} <span className="t3">at {a.company}</span></div><div className="t3 xs">{new Date(h.at).toLocaleString()}</div></div>)}
      </div></div></section>}
    </div>
  );
}

export function Resume({ b }: { b: Bundle }) {
  const st = resumes.use();
  const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null); const [over, setOver] = useState(false);
  const active = st.list.find(r => r.id === st.active) ?? null;
  async function add(f: File) {
    setBusy(true); setErr(null);
    try {
      if (f.size > 8e6) throw new Error("That file is over 8 MB. Export a smaller PDF or DOCX.");
      const text = await readFile(f);
      if (text.trim().length < 200) throw new Error("Very little text came out of that file. If it is a scanned PDF, export it with selectable text.");
      const x = extractSkills(text);
      const r: R = { id: crypto.randomUUID(), name: f.name.replace(/\.[^.]+$/, ""), added: new Date().toISOString(), chars: text.length, ...x };
      resumes.set(s => ({ ...s, list: [r, ...s.list], active: r.id }));
    } catch (e) { setErr(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); }
  }
  const demand = useMemo(() => {   // skills employers ask for across your eligible roles
    const m: Record<string, number> = {};
    b.jobs.filter(j => j.eligible || j.family).forEach(j => [...j.matched_skills, ...j.missing_skills].forEach(s => { m[s] = (m[s] ?? 0) + 1; }));
    return Object.entries(m).sort((a, z) => z[1] - a[1]).slice(0, 18);
  }, [b.jobs]);
  const have = new Set(active?.skills ?? []);
  return (
    <div className="page">
      <div className="page-head"><div><h1>Resume</h1><p>Your resume is read in this browser and never uploaded or sent to any model. ATLAS extracts the skills it can see. It never invents or edits achievements.</p></div>
        {active && <label className="row-flex sm"><input type="checkbox" checked={st.rerank} onChange={e => resumes.set(s => ({ ...s, rerank: e.target.checked }))} /><Sparkles size={15} />Rank roles using this resume</label>}</div>
      <div className="grid cols-main">
        <div className="grid" style={{ alignContent: "start" }}>
          <label className={`dropzone${over ? " over" : ""}`} onDragOver={e => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
            onDrop={e => { e.preventDefault(); setOver(false); const f = e.dataTransfer.files[0]; if (f) add(f); }}>
            <FileUp size={26} /><div style={{ fontWeight: 550, color: "var(--text)", marginTop: 8 }}>{busy ? "Reading…" : "Drop a resume, or choose a file"}</div>
            <div className="xs" style={{ marginTop: 4 }}>PDF, DOCX or TXT. Stays on this device.</div>
            <input type="file" accept=".pdf,.docx,.txt" className="sr-only" onChange={e => { const f = e.target.files?.[0]; if (f) add(f); e.target.value = ""; }} />
          </label>
          {err && <p className="pill bad" style={{ height: "auto", padding: "8px 10px" }}>{err}</p>}
          {active && <section className="panel"><div className="panel-head"><h2>{active.name}</h2><span className="t3 xs">{active.skills.length} skills found · {active.chars.toLocaleString()} characters</span></div>
            <div className="panel-body"><div className="row-flex" style={{ flexWrap: "wrap", gap: 6 }}>{active.skills.map(s => <span key={s} className="pill ok">{s}</span>)}</div>
              {active.degrees.length > 0 && <p className="t3 sm" style={{ marginTop: 12 }}>Degrees seen: {active.degrees.join("; ")}</p>}
              <p className="t3 xs" style={{ marginTop: 8 }}>Extraction matches a fixed vocabulary of {active.skills.length ? "known" : ""} tools and methods. Skills written differently may be missed.</p></div></section>}
        </div>
        <div className="grid" style={{ alignContent: "start" }}>
          <section className="panel"><div className="panel-head"><h2>What employers ask for</h2><span className="t3 xs">Across relevant roles</span></div>
            <div className="panel-body bars">{demand.map(([s, n]) => <div key={s} className="bar"><span className="t2">{s}</span><span className="track"><i className={have.has(s) ? "alt" : ""} style={{ width: `${(n / demand[0][1]) * 100}%` }} /></span><span className="v">{n}</span></div>)}
              {active && <p className="t3 xs">Teal bars are skills on your resume; brass bars are gaps.</p>}</div></section>
          <section className="panel"><div className="panel-head"><h2>Versions</h2></div><div className="panel-body">
            {st.list.map(r => <div key={r.id} className="row-flex" style={{ padding: "6px 0" }}><input type="radio" name="active" checked={r.id === st.active} onChange={() => resumes.set(s => ({ ...s, active: r.id }))} aria-label={`Use ${r.name}`} />
              <span className="grow sm">{r.name}<span className="t3"> · {new Date(r.added).toLocaleDateString()}</span></span>
              <button className="icon-btn" aria-label={`Delete ${r.name}`} onClick={() => resumes.set(s => ({ ...s, list: s.list.filter(x => x.id !== r.id), active: s.active === r.id ? null : s.active }))}><Trash2 /></button></div>)}
            {!st.list.length && <p className="t3 sm">No resumes added.</p>}</div></section>
        </div>
      </div>
    </div>
  );
}

export function Settings({ theme, setTheme }: { theme: string; setTheme: (t: string) => void }) {
  const s = seen.use();
  const exportAll = () => { const blob = new Blob([JSON.stringify({ applications: tracker.get(), resumes: resumes.get() }, null, 2)], { type: "application/json" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "atlas-local-data.json"; a.click(); };
  return (
    <div className="page" style={{ maxWidth: 860 }}>
      <div className="page-head"><h1>Settings</h1></div>
      <section className="panel"><div className="panel-body" style={{ paddingTop: 16 }}><dl className="kv">
        <dt>Theme</dt><dd><Seg id="theme" label="Theme" value={theme as string} onChange={t => setTheme(t)} options={[["dark", "Dark"], ["light", "Light"], ["system", "System"]] as const} /></dd>
        <dt>Browser alerts</dt><dd><button className="btn" onClick={async () => { const p = "Notification" in window ? await Notification.requestPermission() : "denied"; seen.set(x => ({ ...x, browserAlerts: p === "granted" })); }}>
          <Bell />{s.browserAlerts ? "On while ATLAS is open" : "Turn on"}</button><p className="t3 xs" style={{ marginTop: 6 }}>Alerts fire for new high-priority roles while a tab is open. Email or phone alerts need a separate free service; not set up.</p></dd>
        <dt>Profile and weights</dt><dd className="t2">Edited in your private <code>config/profile.yaml</code> and the <code>ATLAS_PROFILE_YAML</code> secret. Changes apply on the next pipeline run.</dd>
        <dt>Schedule</dt><dd className="t2">8, 11, 2, 5 and 8 ET (one hour later during daylight time). GitHub can delay scheduled runs.</dd>
        <dt>Data source</dt><dd className="t3 xs" style={{ wordBreak: "break-all" }}>{DATA_URL}</dd>
        <dt>Your local data</dt><dd className="row-flex" style={{ flexWrap: "wrap" }}><button className="btn" onClick={exportAll}><Download />Export tracker and resumes</button>
          <button className="btn" onClick={() => { if (confirm("Delete all tracked applications and resumes from this browser? This cannot be undone.")) { ["atlas.applications.v1", "atlas.applications.v2", "atlas.resumes.v1"].forEach(k => localStorage.removeItem(k)); location.reload(); } }}><Trash2 />Delete local data</button>
          <button className="btn" onClick={() => { lock(); location.reload(); }}><Lock />Lock this device</button></dd>
      </dl></div></section>
    </div>
  );
}
