# ATLAS design system: "field instrument"

ATLAS should feel like a precision survey instrument for one person's job search: dense, calm, exact about uncertainty.

## Tokens (apps/web/src/styles/tokens.css)
- Ground (dark, default): `#0F1716`, panels `#16211F`, lines `#263532`, text `#E8EFEC`.
- Light: cool paper `#F5F7F6`, white panels, ink `#10201C`.
- Brass `#E2B04A` (light `#A26F0E`): live and verified signals, primary action, selection. Used sparingly.
- Sponsorship scale: A teal, B brass, C slate, D grey, E brick. Colour is never the only carrier: every badge shows its letter.
- Type: Bricolage Grotesque (display: page titles, big figures), Geist (UI). Tabular numerals for all figures.
- Radius: 4 / 7 / 10 / 14 by hierarchy (chips, controls, panels, hero). Motion: 120 to 220 ms, only on user action and page change; reduced motion respected.

## Signature
The 24-hour dial on Overview plots each verified original posting from the last 24 hours at the hour it was posted. It is the
only decorative-scale element; everything else is quiet and dense.

## Patterns
- Three-pane workspace (list + tabbed evidence detail) for Opportunities, Graduate and Employers.
- Every claim card answers "how do we know this?" with the source quote.
- Interval bar: a point for a verified time, a span for a bounded interval, an arrow for older than 7 days.
- Command palette (Cmd/Ctrl+K or /), j/k list navigation, o to open the application page.
