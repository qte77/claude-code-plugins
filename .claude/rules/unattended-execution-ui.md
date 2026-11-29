---
paths:
  - "**/*.{html,css,tsx,jsx,vue,svelte}"
---

# UI e2e verification (projects that ship a UI)

Part of [unattended-execution.md](unattended-execution.md).

- Use **polyfetch + its patchright chromium** for e2e UI tests, locally AND against the remote deploy.
- Vary viewport and device emulation; click buttons, dropdowns and other interactive elements to
  verify function and appearance, not just render presence.
- Take screenshots and (opt-in) videos in horizontal and vertical orientation.
- Use the chromium devtools: capture console errors (fail the run on app console errors) and failed
  network requests.
