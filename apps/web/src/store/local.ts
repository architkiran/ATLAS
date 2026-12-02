// Tiny reactive localStorage stores. Everything here stays in this browser; nothing is uploaded.
import { useSyncExternalStore } from "react";

export function createStore<T>(key: string, initial: T) {
  let value: T = (() => { try { const r = localStorage.getItem(key); return r ? JSON.parse(r) as T : initial; } catch { return initial; } })();
  const subs = new Set<() => void>();
  return {
    get: () => value,
    set(next: T | ((v: T) => T)) {
      value = typeof next === "function" ? (next as (v: T) => T)(value) : next;
      try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* storage unavailable: keep in memory */ }
      subs.forEach(f => f());
    },
    use(): T { return useSyncExternalStore(f => { subs.add(f); return () => { subs.delete(f); }; }, () => value); },
  };
}
