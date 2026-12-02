// Application tracker (browser-only until a private backend exists). ATLAS never applies for you.
import type { Job } from "../data";
import { createStore } from "./local";

export const STAGES = ["saved", "preparing", "applied", "assessment", "recruiter screen", "interview", "final interview", "offer", "rejected", "withdrawn", "closed"] as const;
export type Stage = typeof STAGES[number];
export interface App { id: string; title: string; company: string; url: string; stage: Stage; notes: string; followUp: string | null; contact: string; resume: string; updated: string; history: { stage: Stage; at: string }[] }
export const tracker = createStore<Record<string, App>>("atlas.applications.v2", (() => {
  try {   // migrate v1 records
    const v1 = JSON.parse(localStorage.getItem("atlas.applications.v1") || "{}") as Record<string, Partial<App>>;
    return Object.fromEntries(Object.entries(v1).map(([k, a]) => [k, { id: k, title: a.title ?? "", company: a.company ?? "", url: a.url ?? "", stage: (a.stage ?? "saved") as Stage,
      notes: a.notes ?? "", followUp: null, contact: "", resume: "", updated: a.updated ?? new Date().toISOString(), history: [] }]));
  } catch { return {}; }
})());
export function track(job: Job, stage: Stage | null) {
  tracker.set(all => {
    const next = { ...all };
    if (!stage) { delete next[job.id]; return next; }
    const prev = all[job.id];
    const now = new Date().toISOString();
    next[job.id] = prev ? { ...prev, stage, updated: now, history: [...prev.history, { stage, at: now }] }
      : { id: job.id, title: job.title, company: job.company_name, url: job.apply_url, stage, notes: "", followUp: null, contact: "", resume: "", updated: now, history: [{ stage, at: now }] };
    return next;
  });
}
export const patchApp = (id: string, patch: Partial<App>) => tracker.set(all => ({ ...all, [id]: { ...all[id], ...patch, updated: new Date().toISOString() } }));
export function moveApp(id: string, stage: Stage) {
  const now = new Date().toISOString();
  tracker.set(all => ({ ...all, [id]: { ...all[id], stage, updated: now, history: [...all[id].history, { stage, at: now }] } }));
}
