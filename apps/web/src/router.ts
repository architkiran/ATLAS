import { useEffect, useState } from "react";
export const go = (path: string) => { location.hash = "#/" + path; };
export function useRoute(): string[] {
  const read = () => (location.hash.replace(/^#\/?/, "").split("?")[0] || "overview").split("/");
  const [r, setR] = useState(read);
  useEffect(() => { const f = () => setR(read()); addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, []);
  return r;
}
