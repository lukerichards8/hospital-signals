# App design

Exported from Claude Design ("Hospital load forecasting app").

- `Hospital Signals.dc.html`: four phone designs for "Wasatch General", a fictional Salt Lake City hospital. **1d** (last on the page) is the preferred one: an interactive overview with a tap-through signal detail screen.
- `ios-frame.jsx`: phone frame component. `support.js`: Claude Design runtime.
- `reference-screenshot.png`: reference image used while designing.

All numbers in the design are **sample data**. When we wire in real data, change these:

- Signals should be "tamiflu" / "urgent care" / "instacare" searches, not "flu symptoms" (symptom searches didn't help).
- Drop school attendance (no public Utah data, and it didn't help in NYC).
- Utah has no public daily per-hospital ED counts. The headline should be weekly statewide load (or % of ED visits by health district), not "ED visits per day".
