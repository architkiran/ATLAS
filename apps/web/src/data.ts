// Data access. Reads the pipeline's static export. Default: the public `data` branch (updated by each scheduled run),
// so the site shows new data without a rebuild. Override with VITE_DATA_URL (e.g. "./data/" for local dev).
export const DATA_URL: string = import.meta.env.VITE_DATA_URL ?? "https://raw.githubusercontent.com/architkiran/ATLAS/data/export/";

export type Klass = "A" | "B" | "C" | "D" | "E";
export interface Observation { source_id: string; url: string; raw_dates: { name: string; value: string; semantics: string; date_only: boolean; earliest: string | null }[]; first_seen_at: string; last_seen_at: string; active: boolean }
export interface Job {
  id: string; company_name: string; title: string; family: string | null; tier: number | null; seniority: string; countries: string[];
  location: string | null; arrangement: string | null; employment_type: string | null; required_years: number | null; preferred_years: number | null;
  masters_sub: boolean; apply_url: string; canonical_url: string; requisition_id: string | null; original_published_at: string | null;
  freshness_class: string; freshness_reason: string; earliest_possible_at: string | null; latest_possible_at: string | null;
  in_verified_24h: boolean; in_unverified_new: boolean; first_observed_at: string; last_observed_at: string; status: string;
  sponsorship_class: Klass; sponsorship_signal: string; sponsorship_excerpt: { type: string; excerpt?: string; dataset?: string; employer_name?: string; detail?: Record<string, unknown> }[];
  experience_evidence: string[]; needs_review: boolean; review_reasons: string[]; eligible: boolean; gate_reasons: string[];
  rank_score: number; priority: string; score_breakdown: Record<string, number>; matched_skills: string[]; missing_skills: string[];
  observations: Observation[];
  deadline: string | null; deadline_evidence: string | null; salary_min: number | null; salary_max: number | null; salary_currency: string | null; reposted: boolean;
}
export interface Rule { key: string; summary: string; source: string; effective_from?: string; last_verified: string; review_by: string; status: "current" | "contested" | "unverified" }
export interface CountryInfo { rules: Record<string, { route_summary: string; rules: Rule[] }>; registers: Record<string, { employers: number; version: string; retrieved_at: string }> }
export interface Source { id: string; platform: string; slug: string; company_name: string | null; state: string; discovery_method: string;
  discovered_from: string | null; priority: number; consecutive_failures: number; last_attempt_at: string | null; last_success_at: string | null;
  next_run_at: string | null; last_error: string | null; jobs_seen: number; relevant_jobs: number; created_at: string }
export type Counts = Record<string, number>;
export interface Coverage { generated_at: string;
  sources: { registered: number; by_state: Counts; by_platform: Counts; active_by_platform?: Counts; by_method: Counts; never_succeeded: number; stale_3d: number };
  frontier: { by_status: Counts; by_platform: Counts };
  jobs: { relevant_open: number; eligible: number; verified_24h: number; eligible_verified_24h: number; unverified_new: number; needs_review: number;
    by_country: Counts; by_family: Counts; by_sponsorship: Counts; by_freshness: Counts; eligible_by_sponsorship: Counts; timestamp_verified_rate: number; duplicates_merged: number };
  relevant_jobs_by_platform: Counts; top2_platform_share: number }
export interface PipelineRun { id: number; kind: string; scheduled_for: string | null; started_at: string; finished_at: string | null; status: string; stats: Record<string, unknown> }
export interface SourceRun { id: number; source_id: string; pipeline_run_id: number; started_at: string; finished_at: string; ok: number; error_class: string | null; jobs_fetched: number | null; jobs_relevant: number | null; jobs_new: number | null; duration_ms: number }
export interface Bundle { jobs: Job[]; sources: Source[]; coverage: Coverage; runs: { pipeline: PipelineRun[]; source_runs: SourceRun[] }; countries: CountryInfo | null }

// Encrypted exports: {v, kdf, iter, salt, iv, ct}. AES-256-GCM with a PBKDF2-SHA256 key, decrypted only in this browser.
const KEY_STORE = "atlas.key";
let passphrase: string | null = (() => { try { return localStorage.getItem(KEY_STORE); } catch { return null; } })();
let encrypted: boolean | null = null;
export class LockedError extends Error {}
const b64 = (s: string) => Uint8Array.from(atob(s), c => c.charCodeAt(0));
async function decrypt(env: { iter: number; salt: string; iv: string; ct: string }, pass: string): Promise<string> {
  const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(pass), "PBKDF2", false, ["deriveKey"]);
  const key = await crypto.subtle.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt: b64(env.salt), iterations: env.iter }, base, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
  return new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(env.iv) }, key, b64(env.ct)));
}
export function unlock(pass: string, remember: boolean) { passphrase = pass; descCache = null; try { if (remember) localStorage.setItem(KEY_STORE, pass); } catch { /* ignore */ } }
export function lock() { passphrase = null; try { localStorage.removeItem(KEY_STORE); } catch { /* ignore */ } }
async function get<T>(name: string): Promise<T> {
  if (encrypted === null) {
    const m = await fetch(DATA_URL + "meta.json", { cache: "no-cache" });
    encrypted = m.ok ? Boolean((await m.json()).encrypted) : false;
  }
  if (!encrypted) {
    const r = await fetch(DATA_URL + name, { cache: "no-cache" });
    if (!r.ok) throw new Error(`${name}: HTTP ${r.status}`);
    return r.json();
  }
  if (!passphrase) throw new LockedError("locked");
  const r = await fetch(DATA_URL + name + ".enc", { cache: "no-cache" });
  if (!r.ok) throw new Error(`${name}: HTTP ${r.status}`);
  try { return JSON.parse(await decrypt(await r.json(), passphrase)); } catch { lock(); throw new LockedError("wrong passphrase"); }
}
// Links come from untrusted job data: only http(s) URLs are rendered as links.
export const safeUrl = (u: string | null | undefined) => { try { const x = new URL(u ?? ""); return x.protocol === "https:" || x.protocol === "http:" ? x.href : undefined; } catch { return undefined; } };
// The 24h window is evaluated against the viewer's clock, not frozen at export time.
export const isVerified24h = (j: Job) => !!j.original_published_at && j.freshness_class === "verified_original" && Date.now() - new Date(j.original_published_at).getTime() <= 864e5;
export async function loadBundle(): Promise<Bundle> {
  const [jobs, sources, coverage, runs] = await Promise.all([get<Job[]>("jobs.json"), get<Source[]>("sources.json"), get<Coverage>("coverage.json"), get<Bundle["runs"]>("runs.json")]);
  const countries = await get<CountryInfo>("countries.json").catch(e => { if (e instanceof LockedError) throw e; return null; });  // added in a later pipeline version
  return { jobs, sources, coverage, runs, countries };
}
let descCache: Promise<Record<string, string>> | null = null;
export const loadDescriptions = () => (descCache ??= get<Record<string, string>>("descriptions.json"));

// Display helpers. Stored in UTC, shown in America/New_York by default.
export const TZ = "America/New_York";
export const fmtTime = (s: string | null) => s ? new Date(s).toLocaleString("en-US", { timeZone: TZ, month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "—";
export function ago(s: string | null): string {
  if (!s) return "unknown";
  const h = (Date.now() - new Date(s).getTime()) / 36e5;
  if (h < 1) return `${Math.max(1, Math.round(h * 60))} min ago`;
  if (h < 48) return `${Math.round(h)} h ago`;
  return `${Math.round(h / 24)} days ago`;
}
export const COUNTRY: Record<string, string> = { US: "United States", CA: "Canada", GB: "United Kingdom", AU: "Australia", OTHER: "Elsewhere" };
export const FAMILY: Record<string, string> = { data_analytics_bi: "Data analytics and BI", specialized_analyst: "Specialized analyst", technical_data: "Technical data", graduate_programs: "Graduate programs" };
export const KLASS: Record<Klass, string> = { A: "Sponsorship confirmed for role", B: "Employer sponsors, role unconfirmed", C: "Historical sponsorship only", D: "No sponsorship evidence", E: "Sponsorship unavailable" };
export const FRESH: Record<string, string> = { verified_original: "Verified original post", reliable_bounded_interval: "Date known, time not", source_reported_uncertain_semantics: "Source date, meaning unverified", first_observed_only: "First seen by ATLAS only", reposted: "Reposted", unknown: "Unknown", contradictory: "Contradictory dates" };

export const money = (j: Job) => {
  if (!j.salary_min) return null;
  const sym: Record<string, string> = { USD: "$", GBP: "£", CAD: "C$", AUD: "A$", EUR: "€" };
  const f = (n: number) => n >= 1000 ? `${Math.round(n / 1000)}k` : String(n);
  return `${sym[j.salary_currency ?? "USD"] ?? ""}${f(j.salary_min)}${j.salary_max && j.salary_max !== j.salary_min ? `–${f(j.salary_max)}` : ""}`;
};
export const postedAt = (j: Job) => j.original_published_at ?? j.latest_possible_at ?? j.first_observed_at;
export const ISSUE_URL = (url = "") => `https://github.com/architkiran/ATLAS/issues/new?labels=source-request&title=${encodeURIComponent("Source: " + url)}&body=${encodeURIComponent("Careers page or job board URL:\n" + url + "\n\nATLAS reads only issues opened by the repository owner.")}`;
