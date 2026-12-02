// Motion system. One spring for layout, one ease for fades. Everything is disabled by MotionConfig when the
// visitor prefers reduced motion (set at the app root), so components never need to check it themselves.
import { useEffect, useRef, type ReactNode } from "react";
import { animate, motion, useInView, useReducedMotion } from "motion/react";

export const spring = { type: "spring", stiffness: 520, damping: 42, mass: 0.9 } as const;
export const soft = { type: "spring", stiffness: 260, damping: 30 } as const;
export const ease: [number, number, number, number] = [0.2, 0.8, 0.2, 1];

// Counts up from 0 the first time it scrolls into view; jumps straight to the value with reduced motion.
export function Num({ value, duration = 0.9 }: { value: number; duration?: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const reduce = useReducedMotion();
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (reduce || !inView) { el.textContent = value.toLocaleString(); return; }
    const c = animate(0, value, { duration, ease, onUpdate: v => { el.textContent = Math.round(v).toLocaleString(); } });
    return () => c.stop();
  }, [value, inView, reduce, duration]);
  return <span ref={ref} className="num">{value.toLocaleString()}</span>;
}

// Page-level entrance: children rise in once, in sequence. Used once per page, not on every element.
export const Rise = ({ children, i = 0, className, style }: { children: ReactNode; i?: number; className?: string; style?: React.CSSProperties }) => (
  <motion.div className={className} style={style} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
    transition={{ duration: 0.42, ease, delay: 0.04 + i * 0.05 }}>{children}</motion.div>
);
