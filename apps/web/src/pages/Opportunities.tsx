import { useEffect, useMemo, useRef, useState } from "react";
import type { Bundle, Job } from "../data";
import { COUNTRY, FAMILY, isVerified24h } from "../data";
import { JobRow } from "../components/bits";
import { JobDetail } from "../components/JobDetail";
import { go } from "../router";

type Feed = "eligible" | "verified24" | "unverified" | "all";
const FEEDS: [Feed, string][] = [["eligible", "Eligible"], ["verified24", "Verified 24h"], ["unverified", "New, unverified time"], ["all", "All relevant"]];

export function Opportunities({ b, id, preset }: { b: Bundle; id?: string; preset?: { family?: string; title: string } }) {
  const [feed, setFeed] = useState<Feed>("eligible");
  const [country, setCountry] = useState("all");
  const [family, setFamily] = useState(preset?.family ?? "all");
  const [spons, setSpons] = useState("all");
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<"rank" | "recent">("rank");
  const list = useMemo(() => {
    const t = q.trim().toLowerCase();
    const xs = b.jobs.filter(j =>
      (feed === "all" || (feed === "eligible" && j.eligible) || (feed === "verified24" && isVerified24h(j)) || (feed === "unverified" && j.in_unverified_new)) &&
      (country === "all" || j.countries.includes(country)) && (family === "all" || j.family === family) &&
      (spons === "all" || (spons === "AB" ? "AB".includes(j.sponsorship_class) : j.sponsorship_class === spons)) &&
      (!t || `${j.title} ${j.company_name} ${j.location}`.toLowerCase().includes(t)));
    const when = (j: Job) => new Date(j.original_published_at ?? j.latest_possible_at ?? j.first_observed_at).getTime();
    return sort === "rank" ? xs : [...xs].sort((a, c) => when(c) - when(a));
  }, [b.jobs, feed, country, family, spons, q, sort]);
  const sel = list.find(j => j.id === id) ?? b.jobs.find(j => j.id === id) ?? list[0];
  const base = preset?.family ? "graduate" : "jobs";
  const listRef = useRef<HTMLDivElement>(null);
  useEffect(() => {   // j / k keyboard browsing
    const f = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).matches("input, select, textarea")) return;
      const i = list.findIndex(x => x.id === sel?.id);
      if (e.key === "j" && list[i + 1]) go(`${base}/${list[i + 1].id}`);
      if (e.key === "k" && i > 0) go(`${base}/${list[i - 1].id}`);
    };
    addEventListener("keydown", f); return () => removeEventListener("keydown", f);
  }, [list, sel, base]);
  return (
    <div className="split">
      <div className="list" ref={listRef}>
        <div className="filters">
          <div className="line" style={{ justifyContent: "space-between" }}><h1 style={{ fontSize: 20 }}>{preset?.title ?? "Opportunities"}</h1><span className="sub">{list.length.toLocaleString()} roles · j/k to move</span></div>
          <div className="seg" role="group" aria-label="Feed">{FEEDS.map(([k, l]) => <button key={k} aria-pressed={feed === k} onClick={() => setFeed(k)}>{l}</button>)}</div>
          <input type="search" placeholder="Search title, employer, location" value={q} onChange={e => setQ(e.target.value)} aria-label="Search" />
          <div className="line">
            <select aria-label="Country" value={country} onChange={e => setCountry(e.target.value)}><option value="all">All countries</option>{["US", "CA", "GB", "AU"].map(c => <option key={c} value={c}>{COUNTRY[c]}</option>)}</select>
            {!preset?.family && <select aria-label="Family" value={family} onChange={e => setFamily(e.target.value)}><option value="all">All families</option>{Object.entries(FAMILY).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>}
            <select aria-label="Sponsorship" value={spons} onChange={e => setSpons(e.target.value)}><option value="all">Any sponsorship</option><option value="A">A only</option><option value="AB">A or B</option><option value="C">C</option><option value="D">D</option><option value="E">E</option></select>
            <select aria-label="Sort" value={sort} onChange={e => setSort(e.target.value as "rank" | "recent")}><option value="rank">Rank</option><option value="recent">Most recent</option></select>
          </div>
        </div>
        {list.length ? <div className="ledger" role="listbox" aria-label="Roles">{list.slice(0, 500).map(j => <JobRow key={j.id} job={j} selected={j.id === sel?.id} onSelect={() => go(`${base}/${j.id}`)} />)}</div>
          : <p className="empty">No roles match these filters. {feed === "verified24" ? "Only roles whose source documents an original publish time can appear in the verified 24h feed." : "Try another feed or clear filters."}</p>}
        {list.length > 500 && <p className="empty">Showing the top 500. Narrow the filters to see more.</p>}
      </div>
      <div className="detail">{sel ? <JobDetail job={sel} /> : <p className="empty">Select a role to see its evidence.</p>}</div>
    </div>
  );
}
