import { useMemo } from "react";
import { AlarmClock, BadgeCheck, CircleX, Sparkles } from "lucide-react";
import type { Bundle } from "../data";
import { ago } from "../data";
import { motion } from "motion/react";
import { go } from "../router";
import { seen } from "../store/seen";
import { tracker } from "../store/tracker";

export interface Note { id: string; icon: JSX.Element; title: string; body: string; href: string }

// In-app notifications, computed locally from the latest data and what this browser has already seen.
export function useNotes(b: Bundle | null): Note[] {
  const s = seen.use(); const apps = tracker.use();
  return useMemo(() => {
    if (!b) return [];
    const since = s.lastVisit ? +new Date(s.lastVisit) : 0, out: Note[] = [];
    const fresh = b.jobs.filter(j => j.eligible && +new Date(j.first_observed_at) > since && ["exceptional", "strong"].includes(j.priority));
    if (fresh.length) out.push({ id: `new-${b.coverage.generated_at}`, icon: <Sparkles />, title: `${fresh.length} new high-priority role${fresh.length > 1 ? "s" : ""}`,
      body: fresh.slice(0, 3).map(j => `${j.title} at ${j.company_name}`).join("; "), href: "jobs" });
    const a = b.jobs.filter(j => j.eligible && j.sponsorship_class === "A" && +new Date(j.first_observed_at) > since);
    if (a.length) out.push({ id: `a-${b.coverage.generated_at}`, icon: <BadgeCheck />, title: `${a.length} eligible role${a.length > 1 ? "s" : ""} with confirmed sponsorship`, body: a[0].title + " at " + a[0].company_name, href: `jobs/${a[0].id}` });
    for (const j of b.jobs) if (j.deadline && apps[j.id] && +new Date(j.deadline) - Date.now() < 7 * 864e5 && +new Date(j.deadline) > Date.now())
      out.push({ id: `dl-${j.id}`, icon: <AlarmClock />, title: `Deadline ${new Date(j.deadline).toLocaleDateString()}`, body: `${j.title} at ${j.company_name}`, href: `jobs/${j.id}` });
    const open = new Set(b.jobs.map(j => j.id));
    for (const app of Object.values(apps)) if (!open.has(app.id) && !["rejected", "withdrawn", "closed", "offer"].includes(app.stage))
      out.push({ id: `closed-${app.id}`, icon: <CircleX />, title: "A tracked role is no longer listed", body: `${app.title} at ${app.company}`, href: "applications" });
    const last = b.runs.pipeline[0];
    if (last && last.status !== "ok") out.push({ id: `run-${last.id}`, icon: <CircleX />, title: "Latest pipeline run did not finish", body: `Run #${last.id} started ${ago(last.started_at)}`, href: "runs" });
    return out.filter(n => !s.dismissed.includes(n.id));
  }, [b, s, apps]);
}

export function Tray({ notes, onClose }: { notes: Note[]; onClose: () => void }) {
  return (
    <motion.div className="tray" role="dialog" aria-label="Notifications" initial={{ opacity: 0, y: -8, scale: .98 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: -6 }} transition={{ type: "spring", stiffness: 460, damping: 32 }} style={{ transformOrigin: "top right" }}>
      <div className="panel-head"><h2>Notifications</h2>{notes.length > 0 && <button className="btn ghost" onClick={() => seen.set(s => ({ ...s, dismissed: [...s.dismissed, ...notes.map(n => n.id)].slice(-400) }))}>Clear all</button>}</div>
      {notes.map(n => <a key={n.id} className="tray-item" href={`#/${n.href}`} onClick={onClose}>{n.icon}<div><div style={{ fontWeight: 550 }}>{n.title}</div><div className="t3 sm">{n.body}</div></div></a>)}
      {!notes.length && <p className="t3 sm" style={{ padding: "4px 20px 20px" }}>You’re up to date. New high-priority roles, confirmed sponsors, deadlines on tracked roles and pipeline problems show up here.</p>}
    </motion.div>
  );
}
export const openPath = (p: string) => go(p);
