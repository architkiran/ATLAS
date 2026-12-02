import { Fragment, useEffect, useMemo, useRef, useState } from "react";
import { Building2, Briefcase, CornerDownLeft, Moon, Navigation } from "lucide-react";
import type { Bundle } from "../data";
import { motion } from "motion/react";
import { go } from "../router";
import { NAV } from "../nav";

interface Item { id: string; group: string; label: string; hint?: string; icon: JSX.Element; run: () => void }

export function Palette({ b, onClose, toggleTheme }: { b: Bundle | null; onClose: () => void; toggleTheme: () => void }) {
  const [q, setQ] = useState(""); const [i, setI] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => { input.current?.focus(); }, []);
  const items = useMemo<Item[]>(() => {
    const t = q.trim().toLowerCase();
    const pages: Item[] = NAV.flatMap(g => g.items).map(n => ({ id: "p" + n.key, group: "Go to", label: n.label, icon: <Navigation />, run: () => go(n.key) }));
    const actions: Item[] = [{ id: "theme", group: "Actions", label: "Toggle light or dark theme", icon: <Moon />, run: toggleTheme }];
    if (!t) return [...pages, ...actions];
    const match = (s: string) => s.toLowerCase().includes(t);
    const jobs: Item[] = (b?.jobs ?? []).filter(j => match(`${j.title} ${j.company_name} ${j.location ?? ""}`)).slice(0, 8)
      .map(j => ({ id: j.id, group: "Roles", label: j.title, hint: j.company_name, icon: <Briefcase />, run: () => go(`jobs/${j.id}`) }));
    const cos = [...new Set((b?.jobs ?? []).map(j => j.company_name))].filter(match).slice(0, 5)
      .map(c => ({ id: "c" + c, group: "Employers", label: c, icon: <Building2 />, run: () => go(`employers/${encodeURIComponent(c)}`) }));
    return [...jobs, ...cos, ...pages.filter(p => match(p.label)), ...actions.filter(a => match(a.label))];
  }, [q, b, toggleTheme]);
  useEffect(() => setI(0), [q]);
  const choose = (it?: Item) => { if (it) { it.run(); onClose(); } };
  let lastGroup = "";
  return (
    <motion.div className="overlay" onMouseDown={onClose} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: .16 }}>
      <motion.div className="palette" role="dialog" aria-modal="true" aria-label="Command palette" onMouseDown={e => e.stopPropagation()}
        initial={{ opacity: 0, y: -10, scale: .98 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: -6, scale: .99 }} transition={{ type: "spring", stiffness: 480, damping: 34 }}>
        <input ref={input} placeholder="Search roles, employers, pages…" value={q} onChange={e => setQ(e.target.value)} aria-label="Search"
          onKeyDown={e => { if (e.key === "Escape") onClose(); if (e.key === "ArrowDown") { e.preventDefault(); setI(x => Math.min(items.length - 1, x + 1)); }
            if (e.key === "ArrowUp") { e.preventDefault(); setI(x => Math.max(0, x - 1)); } if (e.key === "Enter") choose(items[i]); }} />
        <ul role="listbox">{items.map((it, k) => { const head = it.group !== lastGroup; lastGroup = it.group; return (<Fragment key={it.id}>
          {head && <div className="group">{it.group}</div>}
          <li role="option" aria-selected={k === i} onMouseEnter={() => setI(k)} onClick={() => choose(it)}>{it.icon}<span className="grow ellipsis">{it.label}</span>
            {it.hint && <span className="t3 sm ellipsis" style={{ maxWidth: 200 }}>{it.hint}</span>}{k === i && <CornerDownLeft />}</li></Fragment>); })}
          {!items.length && <li className="t3">No matches.</li>}</ul>
      </motion.div>
    </motion.div>
  );
}
