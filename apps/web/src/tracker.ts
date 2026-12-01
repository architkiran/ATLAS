// Application tracker. Stored only in this browser (localStorage) until a private Supabase backend is authorized.
// Never auto-applies. Nothing here is sent anywhere.
import { useCallback, useSyncExternalStore } from "react";
import type { Job } from "./data";

export const STAGES = ["saved", "preparing", "applied", "assessment", "recruiter screen", "interview", "final interview", "offer", "rejected", "withdrawn", "closed"];
export interface App { id: string; title: string; company: string; url: string; stage: string; notes: string; updated: string }
const KEY = "atlas.applications.v1";
const subs = new Set<() => void>();
function read(): Record<string, App> { try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; } }
let cache = read();
function write(v: Record<string, App>) { cache = v; try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* storage unavailable */ } subs.forEach(f => f()); }

export function useTracker() {
  const all = useSyncExternalStore(f => { subs.add(f); return () => subs.delete(f); }, () => cache);
  const set = useCallback((job: Job, stage: string | null) => {
    const next = { ...cache };
    if (!stage) delete next[job.id];
    else next[job.id] = { id: job.id, title: job.title, company: job.company_name, url: job.apply_url, stage, notes: cache[job.id]?.notes ?? "", updated: new Date().toISOString() };
    write(next);
  }, []);
  const setStage = useCallback((id: string, stage: string) => write({ ...cache, [id]: { ...cache[id], stage, updated: new Date().toISOString() } }), []);
  const setNotes = useCallback((id: string, notes: string) => write({ ...cache, [id]: { ...cache[id], notes } }), []);
  return { all, get: (id: string) => all[id], set, setStage, setNotes };
}
