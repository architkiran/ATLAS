import { useEffect, useState } from "react";
import type { Bundle } from "./data";
import { LockedError, ago, loadBundle, lock, unlock } from "./data";
import { Mark } from "./components/bits";
import { useRoute } from "./router";
import { Overview } from "./pages/Overview";
import { Opportunities } from "./pages/Opportunities";
import { Agents, Employers, Review, Sources } from "./pages/Ops";
import { Applications, Settings } from "./pages/Personal";

const NAV: [string, string][] = [["overview", "Overview"], ["jobs", "Opportunities"], ["graduate", "Graduate programs"], ["employers", "Employers"],
  ["sources", "Sources"], ["runs", "Pipeline runs"], ["review", "Review queue"], ["applications", "Applications"], ["settings", "Settings"]];

function useTheme(): [string, (t: string) => void] {
  const [t, setT] = useState(() => { try { return localStorage.getItem("atlas.theme") ?? "system"; } catch { return "system"; } });
  useEffect(() => {
    const mq = matchMedia("(prefers-color-scheme: dark)");
    const apply = () => document.documentElement.dataset.theme = t === "system" ? (mq.matches ? "dark" : "light") : t;
    apply(); mq.addEventListener("change", apply); try { localStorage.setItem("atlas.theme", t); } catch { /* ignore */ }
    return () => mq.removeEventListener("change", apply);
  }, [t]);
  return [t, setT];
}

export function App() {
  const route = useRoute();
  const [theme, setTheme] = useTheme();
  const [b, setB] = useState<Bundle | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [locked, setLocked] = useState<string | null>(null);
  const load = () => loadBundle().then(x => { setB(x); setLocked(null); setErr(null); })
    .catch(e => e instanceof LockedError ? setLocked(e.message) : setErr(String(e)));
  useEffect(() => { load(); }, []);
  const page = route[0];
  const counts: Record<string, number | undefined> = b ? { jobs: b.coverage.jobs.eligible, review: b.coverage.jobs.needs_review, sources: b.coverage.sources.by_state.active } : {};
  let body: JSX.Element;
  if (locked) body = <Unlock reason={locked} onUnlock={(p, r) => { unlock(p, r); load(); }} />;
  else if (err) body = <div className="empty"><h1>Data could not be loaded</h1><p>{err}</p><p>The pipeline publishes data after its first successful run. If this persists, check the Actions tab of the repository.</p></div>;
  else if (!b && !["applications", "settings"].includes(page)) body = <div className="empty" aria-busy="true">Loading the latest survey…</div>;
  else switch (page) {
    case "jobs": body = <Opportunities b={b!} id={route[1]} />; break;
    case "graduate": body = <Opportunities b={b!} id={route[1]} preset={{ family: "graduate_programs", title: "Graduate programs" }} />; break;
    case "employers": body = <Employers b={b!} />; break;
    case "sources": body = <Sources b={b!} />; break;
    case "runs": body = <Agents b={b!} />; break;
    case "review": body = <Review b={b!} />; break;
    case "applications": body = <Applications />; break;
    case "settings": body = <Settings theme={theme} setTheme={setTheme} />; break;
    default: body = <Overview b={b!} />;
  }
  return (
    <div className="shell">
      <nav className="rail" aria-label="Main">
        <div className="mark"><Mark />ATLAS</div>
        <div className="nav">{NAV.map(([k, l]) => <a key={k} href={`#/${k}`} aria-current={page === k ? "page" : undefined}><span>{l}</span>{counts[k] !== undefined && <span className="n">{counts[k]!.toLocaleString()}</span>}</a>)}</div>
        <div className="rail-foot">{b && <span>Data from {ago(b.coverage.generated_at)}</span>}{b && <button className="btn" onClick={() => { lock(); location.reload(); }}>Lock</button>}</div>
      </nav>
      <nav className="mobile-nav" aria-label="Main">{NAV.map(([k, l]) => <a key={k} href={`#/${k}`} aria-current={page === k ? "page" : undefined}>{l}</a>)}</nav>
      <main className="main">{body}</main>
    </div>
  );
}

function Unlock({ reason, onUnlock }: { reason: string; onUnlock: (p: string, remember: boolean) => void }) {
  const [p, setP] = useState(""); const [r, setR] = useState(true);
  return (
    <form className="empty" onSubmit={e => { e.preventDefault(); if (p) onUnlock(p, r); }} style={{ display: "grid", gap: 12, maxWidth: 420 }}>
      <h1>Unlock ATLAS</h1>
      <p className="sub">Your data is encrypted. Enter the passphrase you saved as the ATLAS_DATA_KEY secret. It is checked only in this browser.</p>
      {reason === "wrong passphrase" && <p className="warn">That passphrase did not decrypt the data. Check it and try again.</p>}
      <input type="password" autoFocus autoComplete="current-password" aria-label="Passphrase" value={p} onChange={e => setP(e.target.value)}
        style={{ background: "var(--surface)", border: "1px solid var(--rule)", borderRadius: 6, padding: "8px 10px" }} />
      <label className="sub"><input type="checkbox" checked={r} onChange={e => setR(e.target.checked)} /> Remember on this device</label>
      <button className="btn primary" type="submit">Unlock</button>
    </form>
  );
}
