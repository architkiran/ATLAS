// Notification state: what the person has already seen. Notifications are computed locally from the latest data.
import { createStore } from "./local";
export const seen = createStore<{ lastVisit: string | null; dismissed: string[]; browserAlerts: boolean }>("atlas.seen.v1", { lastVisit: null, dismissed: [], browserAlerts: false });
