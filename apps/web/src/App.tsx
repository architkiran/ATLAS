import { useCallback, useEffect, useRef, useState } from "react";
import { Bell, KeyRound, Moon, Search, Sun } from "lucide-react";
import { AnimatePresence, LayoutGroup, MotionConfig, motion } from "motion/react";
import { spring } from "./ui/motion";
import type { Bundle } from "./data";
import { LockedError, ago, loadBundle, unlock } from "./data";
import { NAV } from "./nav";
import { useRoute } from "./router";
import { Palette } from "./components/Palette";
import { Tray, useNotes } from "./components/Tray";
import { seen } from "./store/seen";
import { Overview } from "./pages/Overview";
import { Opportunities } from "./pages/Opportunities";
import { Countries, Employers, Evidence } from "./pages/Intel";
import { Pipeline, Review, Sources } from "./pages/Ops";
import { Applications, Resume, Settings } from "./pages/Personal";

function useTheme(): [string, (t: string) => void, () => void] {
  const [t, setT] = useState(() => { try { return localStorage.getItem("atlas.theme") ?? "dark"; } catch { return "dark"; } });
  useEffect(() => {
    const mq = matchMedia("(prefers-color-scheme: dark)");
    const apply = () => { document.documentElement.dataset.theme = t === "system" ? (mq.matches ? "dark" : "light") : t; };
    apply(); mq.addEventListener("change", apply); try { localStorage.setItem("atlas.theme", t); } catch { /* ignore */ }
    return () => mq.removeEventListener("change", apply);
  }, [t]);
  const toggle = useCallback(() => setT(x => (x === "light" ? "dark" : "light")), []);
  return [t, setT, toggle];
}

const Mark = () => (<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden>
  <circle cx="12" cy="12" r="10" /><circle cx="12" cy="12" r="6.2" opacity=".6" /><path d="M12 2v3M12 19v3M2 12h3M19 12h3" /><circle cx="12" cy="12" r="1.6" fill="currentColor" /></svg>);

export function App() {
  const route = useRoute();
  const [theme, setTheme, toggleTheme] = useTheme();
  const [b, setB] = useState<Bundle | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [locked, setLocked] = useState<string | null>(null);
  const [palette, setPalette] = useState(false);
  const [tray, setTray] = useState(false);
  const notes = useNotes(b);
  const alerted = useRef(false);
  const load = useCallback(() => loadBundle().then(x => { setB(x); setLocked(null); setErr(null); })
    .catch(e => (e instanceof LockedError ? setLocked(e.message) : setErr(String(e)))), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {   // remember the visit when leaving, so "new since last visit" stays meaningful
    const f = () => { if (document.visibilityState === "hidden" && b) seen.set(s => ({ ...s, lastVisit: new Date().toISOString() })); };
    document.addEventListener("visibilitychange", f); return () => document.removeEventListener("visibilitychange", f);
  }, [b]);
  useEffect(() => {
    if (alerted.current || !notes.length || !seen.get().browserAlerts || !("Notification" in window) || Notification.permission !== "granted") return;
    alerted.current = true; new Notification("ATLAS", { body: notes[0].title + (notes.length > 1 ? ` (+${notes.length - 1} more)` : "") });
  }, [notes]);
  useEffect(() => {
    const f = (e: KeyboardEvent) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setPalette(p => !p); }
      if (e.key === "/" && !(e.target as HTMLElement).matches("input, textarea, select")) { e.preventDefault(); setPalette(true); } };
    addEventListener("keydown", f); return () => removeEventListener("keydown", f);
  }, []);
  const page = route[0];
  const counts: Record<string, number | undefined> = b ? { jobs: b.coverage.jobs.eligible, review: b.coverage.jobs.needs_review, sources: b.coverage.sources.by_state.active,
    graduate: b.jobs.filter(j => j.family === "graduate_programs").length } : {};
  const needsData = !["applications", "settings"].includes(page);
  let body: JSX.Element;
  if (locked) body = <Unlock wrong={locked === "wrong passphrase"} onUnlock={(p, r) => { unlock(p, r); load(); }} />;
  else if (err && needsData) body = <div className="empty"><h2>Data could not be loaded</h2><p className="sm">{err}</p><p className="sm" style={{ marginTop: 8 }}>The pipeline publishes data after each run. If this persists, check the repository's Actions tab.</p></div>;
  else if (!b && needsData) body = <div className="page"><div className="skeleton" style={{ height: 220, marginBottom: 16 }} /><div className="skeleton" style={{ height: 90, marginBottom: 16 }} /><div className="skeleton" style={{ height: 420 }} /></div>;
  else switch (page) {
    case "jobs": body = <Opportunities b={b!} id={route[1]} />; break;
    case "graduate": body = <Opportunities b={b!} id={route[1]} preset={{ family: "graduate_programs", title: "Graduate programs", base: "graduate" }} />; break;
    case "countries": body = <Countries b={b!} code={route[1]} />; break;
    case "employers": body = <Employers b={b!} name={route[1] ? decodeURIComponent(route[1]) : undefined} />; break;
    case "evidence": body = <Evidence b={b!} />; break;
    case "sources": body = <Sources b={b!} />; break;
    case "runs": body = <Pipeline b={b!} />; break;
    case "review": body = <Review b={b!} />; break;
    case "resume": body = <Resume b={b!} />; break;
    case "applications": body = <Applications />; break;
    case "settings": body = <Settings theme={theme} setTheme={setTheme} />; break;
    default: body = <Overview b={b!} />;
  }
  const stale = b ? Date.now() - +new Date(b.coverage.generated_at) > 14 * 36e5 : false;
  return (
    <MotionConfig reducedMotion="user"><LayoutGroup>
    <div className="shell">
      <nav className="rail" aria-label="Main">
        <div className="brand"><Mark /><b>ATLAS</b></div>
        {NAV.map(g => <div key={g.label} className="nav-group"><span>{g.label}</span><div className="nav">
          {g.items.map(n => { const active = page === n.key; return <a key={n.key} href={`#/${n.key}`} aria-current={active ? "page" : undefined}>
            {active && <motion.span layoutId="nav-pill" className="nav-pill" transition={spring} />}
            <n.icon /><span>{n.label}</span>{counts[n.key] !== undefined && <span className="count">{counts[n.key]!.toLocaleString()}</span>}</a>; })}</div></div>)}
        <div className="rail-foot">{b ? <span className={`live${stale ? " stale" : ""}`}><i />Data from {ago(b.coverage.generated_at)}</span> : <span>Connecting…</span>}
          <span className="t4">Private · encrypted · $0</span></div>
      </nav>
      <header className="topbar">
        <button className="search-trigger" onClick={() => setPalette(true)} aria-label="Search (Command K)"><Search /><span className="grow">Search roles, employers, pages</span><span className="hint"><kbd>⌘</kbd> <kbd>K</kbd></span></button>
        <div className="grow" />
        <button className="icon-btn" aria-label={`Notifications${notes.length ? `, ${notes.length} new` : ""}`} onClick={() => setTray(t => !t)}><Bell />{notes.length > 0 && <span className="dot" />}</button>
        <button className="icon-btn" aria-label="Toggle theme" onClick={toggleTheme}>{theme === "light" ? <Moon /> : <Sun />}</button>
      </header>
      <nav className="mobile-nav" aria-label="Main">{NAV.flatMap(g => g.items).map(n => <a key={n.key} href={`#/${n.key}`} aria-current={page === n.key ? "page" : undefined}>{n.label}</a>)}</nav>
      <main className="main" onClick={() => tray && setTray(false)}>
        <AnimatePresence mode="wait"><motion.div key={page + (locked ? "-locked" : "")} initial={{ opacity: 0, y: 8, filter: "blur(4px)" }} animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
          exit={{ opacity: 0, y: -4, filter: "blur(2px)" }} transition={{ duration: .24, ease: [0.2, 0.8, 0.2, 1] }}>{body}</motion.div></AnimatePresence>
      </main>
      <AnimatePresence>{tray && <Tray key="tray" notes={notes} onClose={() => setTray(false)} />}</AnimatePresence>
      <AnimatePresence>{palette && <Palette key="palette" b={b} onClose={() => setPalette(false)} toggleTheme={toggleTheme} />}</AnimatePresence>
    </div>
    </LayoutGroup></MotionConfig>
  );
}

function Unlock({ wrong, onUnlock }: { wrong: boolean; onUnlock: (p: string, remember: boolean) => void }) {
  const [p, setP] = useState(""); const [r, setR] = useState(true); const [busy, setBusy] = useState(false);
  useEffect(() => { if (wrong) setBusy(false); }, [wrong]);
  return (
    <div style={{ minHeight: "calc(100vh - var(--top))", display: "grid", placeItems: "center", padding: 24 }}>
      <motion.form className="panel" initial={{ opacity: 0, y: 14, scale: .98 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ type: "spring", stiffness: 300, damping: 28 }} style={{ width: "min(420px, 100%)", padding: 32, display: "grid", gap: 16 }} onSubmit={e => { e.preventDefault(); if (p) { setBusy(true); onUnlock(p, r); } }}>
        <span className="mono lg" style={{ background: "var(--brass-soft)", color: "var(--brass)" }}><KeyRound size={20} /></span>
        <div><h1 style={{ fontSize: 24 }}>Unlock ATLAS</h1><p className="t3 sm" style={{ marginTop: 6 }}>Your data is encrypted. Enter the passphrase you saved as the ATLAS_DATA_KEY secret. It is checked only in this browser.</p></div>
        {wrong && <p className="pill bad" style={{ height: "auto", padding: "8px 10px" }}>That passphrase did not decrypt the data. Check it and try again.</p>}
        <input className="input" style={{ height: 40 }} type="password" autoFocus autoComplete="current-password" aria-label="Passphrase" value={p} onChange={e => setP(e.target.value)} />
        <label className="row-flex sm t2"><input type="checkbox" checked={r} onChange={e => setR(e.target.checked)} />Remember on this device</label>
        <button className="btn primary lg" type="submit" disabled={busy}>{busy ? "Decrypting…" : "Unlock"}</button>
      </motion.form>
    </div>
  );
}
