import { useEffect, useMemo, useState } from "react";
import { BadgeCheck, Banknote, CalendarClock, Search, ShieldCheck, Sparkles } from "lucide-react";
import type { Bundle, Job } from "../data";
import { COUNTRY, FAMILY, isVerified24h, postedAt } from "../data";
import { JobRow } from "../components/JobRow";
import { JobDetail } from "../components/JobDetail";
import { go } from "../router";
import { activeResume, resumes } from "../store/resume";
import { rerank } from "../score";
import { Empty } from "../ui";

type Feed = "eligible" | "verified24" | "unverified" | "all";

export function Opportunities({ b, id, preset }: { b: Bundle; id?: string; preset?: { family: string; title: string; base: string } }) {
  const rs = resumes.use(); const r = rs.rerank ? activeResume(rs) : null;
  const [feed, setFeed] = useState<Feed>("eligible");
  const [country, setCountry] = useState("all");
  const [family, setFamily] = useState(preset?.family ?? "all");
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<"rank" | "recent" | "deadline">(preset ? "deadline" : "rank");
  const [flags, setFlags] = useState({ ab: false, salary: false, deadline: false, remote: false });
  const base = preset?.base ?? "jobs";
  const scored = useMemo(() => b.jobs.map(j => ({ j, s: rerank(j, r).score })), [b.jobs, r]);
  const pool = scored.filter(({ j }) => (country === "all" || j.countries.includes(country)) && (family === "all" || j.family === family));
  const counts = { eligible: pool.filter(x => x.j.eligible).length, verified24: pool.filter(x => isVerified24h(x.j)).length,
    unverified: pool.filter(x => x.j.in_unverified_new).length, all: pool.length };
  const list = useMemo(() => {
    const t = q.trim().toLowerCase();
    const xs = pool.filter(({ j }) => (feed === "all" || (feed === "eligible" && j.eligible) || (feed === "verified24" && isVerified24h(j)) || (feed === "unverified" && j.in_unverified_new))
      && (!flags.ab || "AB".includes(j.sponsorship_class)) && (!flags.salary || j.salary_min) && (!flags.deadline || j.deadline) && (!flags.remote || j.arrangement === "remote")
      && (!t || `${j.title} ${j.company_name} ${j.location ?? ""}`.toLowerCase().includes(t)));
    const when = (j: Job) => +new Date(postedAt(j));
    if (sort === "recent") xs.sort((a, z) => when(z.j) - when(a.j));
    else if (sort === "deadline") xs.sort((a, z) => (a.j.deadline ? +new Date(a.j.deadline) : 9e15) - (z.j.deadline ? +new Date(z.j.deadline) : 9e15) || z.s - a.s);
    else xs.sort((a, z) => Number(z.j.eligible) - Number(a.j.eligible) || z.s - a.s);
    return xs;
  }, [pool, feed, flags, q, sort]);
  const sel = list.find(x => x.j.id === id)?.j ?? b.jobs.find(j => j.id === id) ?? list[0]?.j;
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).matches("input, select, textarea") || e.metaKey || e.ctrlKey) return;
      const i = list.findIndex(x => x.j.id === sel?.id);
      if ((e.key === "j" || e.key === "ArrowDown") && list[i + 1]) { e.preventDefault(); go(`${base}/${list[i + 1].j.id}`); }
      if ((e.key === "k" || e.key === "ArrowUp") && i > 0) { e.preventDefault(); go(`${base}/${list[i - 1].j.id}`); }
      if (e.key === "o" && sel) window.open(sel.apply_url, "_blank", "noopener");
    };
    addEventListener("keydown", f); return () => removeEventListener("keydown", f);
  }, [list, sel, base]);
  const flag = (k: keyof typeof flags) => () => setFlags(f => ({ ...f, [k]: !f[k] }));
  return (
    <div className="workspace">
      <div className="pane">
        <div className="toolbar">
          <div className="row-flex" style={{ justifyContent: "space-between" }}><h1 style={{ fontSize: 22 }}>{preset?.title ?? "Opportunities"}</h1>
            <span className="t3 xs">j / k to move · o to open</span></div>
          <div className="seg" role="group" aria-label="Feed">
            {([["eligible", "Eligible"], ["verified24", "Verified 24h"], ["unverified", "New, unverified time"], ["all", "All"]] as const).map(([k, l]) =>
              <button key={k} aria-pressed={feed === k} onClick={() => setFeed(k)}>{l}<span className="n">{counts[k]}</span></button>)}
          </div>
          <div className="row-flex">
            <label className="search-trigger" style={{ flex: 1, cursor: "text" }}><Search /><input value={q} onChange={e => setQ(e.target.value)} placeholder="Filter by title, employer or place" aria-label="Filter roles"
              style={{ border: 0, background: "none", outline: "none", width: "100%", color: "var(--text)" }} /></label>
            <select className="input" aria-label="Sort" value={sort} onChange={e => setSort(e.target.value as typeof sort)}><option value="rank">Best match</option><option value="recent">Most recent</option><option value="deadline">Deadline</option></select>
          </div>
          <div className="chips">
            <select className="input" aria-label="Country" value={country} onChange={e => setCountry(e.target.value)} style={{ height: 28, borderRadius: 999 }}>
              <option value="all">All countries</option>{["US", "CA", "GB", "AU"].map(c => <option key={c} value={c}>{COUNTRY[c]}</option>)}</select>
            {!preset && <select className="input" aria-label="Job family" value={family} onChange={e => setFamily(e.target.value)} style={{ height: 28, borderRadius: 999 }}>
              <option value="all">All families</option>{Object.entries(FAMILY).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>}
            <button className="chip" aria-pressed={flags.ab} onClick={flag("ab")}><ShieldCheck />Sponsorship A or B</button>
            <button className="chip" aria-pressed={flags.salary} onClick={flag("salary")}><Banknote />Salary stated</button>
            <button className="chip" aria-pressed={flags.deadline} onClick={flag("deadline")}><CalendarClock />Has deadline</button>
            <button className="chip" aria-pressed={flags.remote} onClick={flag("remote")}>Remote</button>
            {r && <span className="chip" aria-pressed="true"><Sparkles />Resume ranking on</span>}
          </div>
        </div>
        {list.length ? <div className="list" role="listbox" aria-label="Roles">{list.slice(0, 400).map(({ j, s }) =>
          <JobRow key={j.id} job={j} score={s} selected={j.id === sel?.id} onSelect={() => go(`${base}/${j.id}`)} />)}
          {list.length > 400 && <p className="t3 sm" style={{ padding: 16 }}>Showing the first 400 of {list.length.toLocaleString()}. Narrow the filters to see the rest.</p>}</div>
          : <Empty icon={<BadgeCheck />} title="No roles match">{feed === "verified24" ? "Only roles whose source documents an original publish time can enter the verified 24-hour feed." : "Try another feed or clear a filter."}</Empty>}
      </div>
      <div className="pane">{sel ? <JobDetail job={sel} /> : <Empty title="Select a role">Its evidence, fit and sources appear here.</Empty>}</div>
    </div>
  );
}
