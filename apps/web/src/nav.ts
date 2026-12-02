import { Activity, Building2, ClipboardList, FileText, Gauge, Globe2, GraduationCap, Inbox, Radar, Scale, Settings, Telescope } from "lucide-react";
export const NAV = [
  { label: "Discover", items: [{ key: "overview", label: "Overview", icon: Gauge }, { key: "jobs", label: "Opportunities", icon: Telescope },
    { key: "graduate", label: "Graduate programs", icon: GraduationCap }, { key: "countries", label: "Countries", icon: Globe2 }] },
  { label: "Intelligence", items: [{ key: "employers", label: "Employers", icon: Building2 }, { key: "evidence", label: "Evidence", icon: Scale },
    { key: "sources", label: "Sources", icon: Radar }, { key: "runs", label: "Pipeline", icon: Activity }] },
  { label: "You", items: [{ key: "applications", label: "Applications", icon: ClipboardList }, { key: "resume", label: "Resume", icon: FileText },
    { key: "review", label: "Review queue", icon: Inbox }, { key: "settings", label: "Settings", icon: Settings }] },
];
