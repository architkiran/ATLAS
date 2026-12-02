import { BadgeCheck, CalendarClock, Repeat2 } from "lucide-react";
import type { Job } from "../data";
import { ago, isVerified24h, money, postedAt } from "../data";
import { motion } from "motion/react";
import { Monogram, Ring, Sp } from "../ui";
import { spring } from "../ui/motion";

export function JobRow({ job, score, selected, onSelect, index = 0, group = "list" }: { job: Job; score?: number; selected?: boolean; onSelect: () => void; index?: number; group?: string }) {
  const m = money(job), v24 = isVerified24h(job);
  return (
    <motion.button className="job" aria-selected={selected} onClick={onSelect}
      initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.32, ease: [0.2, 0.8, 0.2, 1], delay: Math.min(index, 14) * 0.025 }}>
      {selected && <motion.span layoutId={`sel-${group}`} className="job-sel" transition={spring} />}
      <Monogram name={job.company_name} />
      <span style={{ minWidth: 0 }}>
        <div className="title ellipsis">{job.title}</div>
        <div className="sub ellipsis">{job.company_name} · {job.location ?? "Location not stated"}</div>
        <div className="tags">
          <Sp k={job.sponsorship_class} />
          {v24 ? <span className="pill brass"><BadgeCheck />Verified {ago(job.original_published_at)}</span>
            : <span className="pill" title={job.original_published_at ? "Original publication time from the source" : job.latest_possible_at ? "Date reported by the source; its meaning is unverified" : "When ATLAS first saw it"}>
              {job.original_published_at ? "Posted " : job.latest_possible_at ? "Source date " : "First seen "}{ago(postedAt(job))}</span>}
          {job.reposted && <span className="pill"><Repeat2 />Reposted</span>}
          {m && <span className="pill num">{m}</span>}
          {job.deadline && <span className="pill bad"><CalendarClock />Closes {new Date(job.deadline).toLocaleDateString(undefined, { month: "short", day: "numeric" })}</span>}
        </div>
      </span>
      <span className="right"><Ring value={job.eligible ? (score ?? job.rank_score) : null} muted={!job.eligible} /></span>
    </motion.button>
  );
}
