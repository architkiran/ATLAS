import { useEffect, useState } from "react";
import type { Bundle } from "./data";
import { ago, loadBundle } from "./data";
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
  useEffect(() => { loadBundle().then(setB).catch(e => setErr(String(e))); }, []);
  const page = route[0];
  const counts: Record<string, number | undefined> = b ? { jobs: b.coverage.jobs.eligible, review: b.coverage.jobs.needs_review, sources: b.coverage.sources.by_state.active } : {};
  let body: JSX.Element;
  if (err) body = <div className="empty"><h1>Data could not be loaded</h1><p>{err}</p><p>The pipeline publishes data after its first successful run. If this persists, check the Actions tab of the repository.</p></div>;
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
        <div className="rail-foot">{b && <span>Data from {ago(b.coverage.generated_at)}</span>}</div>
      </nav>
      <nav className="mobile-nav" aria-label="Main">{NAV.map(([k, l]) => <a key={k} href={`#/${k}`} aria-current={page === k ? "page" : undefined}>{l}</a>)}</nav>
      <main className="main">{body}</main>
    </div>
  );
}
