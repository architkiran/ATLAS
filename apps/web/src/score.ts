// Optional re-ranking with the active resume. Only the skills component (default weight 0.25) is recomputed, locally,
// from skills the posting asks for that ATLAS already extracted. Every other component is the pipeline's.
import type { Job } from "./data";
import type { Resume } from "./store/resume";

export function rerank(j: Job, r: Resume | null): { score: number; matched: string[]; missing: string[] } {
  if (!r) return { score: j.rank_score, matched: j.matched_skills, missing: j.missing_skills };
  const asked = new Set([...j.matched_skills, ...j.missing_skills]);
  const have = new Set(r.skills);
  const matched = [...asked].filter(s => have.has(s)), missing = [...asked].filter(s => !have.has(s));
  const newSkills = asked.size ? Math.min(1, matched.length / Math.min(6, asked.size)) : j.score_breakdown.skills ?? 0.3;
  const score = j.rank_score + 25 * (newSkills - (j.score_breakdown.skills ?? 0));
  return { score: Math.max(0, Math.min(100, score)), matched, missing };
}
