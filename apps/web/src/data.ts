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
}
export interface Source { id: string; platform: string; slug: string; company_name: string | null; state: string; discovery_method: string;
  discovered_from: string | null; priority: number; consecutive_failures: number; last_attempt_at: string | null; last_success_at: string | null;
  next_run_at: string | null; last_error: string | null; jobs_seen: number; relevant_jobs: number; created_at: string }
export type Counts = Record<string, number>;
export interface Coverage { generated_at: string;
  sources: { registered: number; by_state: Counts; by_platform: Counts; by_method: Counts; never_succeeded: number; stale_3d: number };
  frontier: { by_status: Counts; by_platform: Counts };
  jobs: { relevant_open: number; eligible: number; verified_24h: number; eligible_verified_24h: number; unverified_new: number; needs_review: number;
    by_country: Counts; by_family: Counts; by_sponsorship: Counts; by_freshness: Counts; eligible_by_sponsorship: Counts; timestamp_verified_rate: number; duplicates_merged: number };
  relevant_jobs_by_platform: Counts; top2_platform_share: number }
export interface PipelineRun { id: number; kind: string; scheduled_for: string | null; started_at: string; finished_at: string | null; status: string; stats: Record<string, unknown> }
export interface SourceRun { id: number; source_id: string; pipeline_run_id: number; started_at: string; finished_at: string; ok: number; error_class: string | null; jobs_fetched: number | null; jobs_relevant: number | null; jobs_new: number | null; duration_ms: number }
export interface Bundle { jobs: Job[]; sources: Source[]; coverage: Coverage; runs: { pipeline: PipelineRun[]; source_runs: SourceRun[] } }

async function get<T>(name: string): Promise<T> {
  const r = await fetch(DATA_URL + name, { cache: "no-cache" });
  if (!r.ok) throw new Error(`${name}: HTTP ${r.status}`);
  return r.json();
}
export async function loadBundle(): Promise<Bundle> {
  const [jobs, sources, coverage, runs] = await Promise.all([get<Job[]>("jobs.json"), get<Source[]>("sources.json"), get<Coverage>("coverage.json"), get<Bundle["runs"]>("runs.json")]);
  return { jobs, sources, coverage, runs };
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
