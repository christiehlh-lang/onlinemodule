# Emergency Triage Handbook

A self-contained, installable **Progressive Web App (PWA)** clinical quick-reference:
Australasian Triage Scale, paediatric primary survey, mental health triage, abnormal
vital signs, adult/newborn resuscitation algorithms, NSW major-trauma transfer, and
common lab reference ranges — with full-text search.

Once opened online and saved to your phone, **it works completely offline.**

> **Clinical reference only.** Summary content for quick bedside reference. It does not
> replace full clinical guidelines, local policy, or clinical judgement. Always confirm
> against the current source documents and escalate per local protocol.

## Save it to your phone

The app must be opened from a web address (`https://…`) once, with a connection, so the
phone can download and cache it. After that it runs offline.

**iPhone / iPad (Safari)**
1. Open the app's URL in **Safari**.
2. Tap the **Share** button (square with an up arrow).
3. Tap **Add to Home Screen**, then **Add**.
4. Launch it from the new home-screen icon — it now works with no signal.

**Android (Chrome)**
1. Open the app's URL in **Chrome**.
2. Tap **Install app** in the blue banner (or **⋮ → Install app / Add to Home screen**).
3. Launch it from the home-screen icon — it works offline.

## How the offline part works

- `manifest.webmanifest` makes it installable (name, icons, standalone display, colours).
- `sw.js` is a service worker that pre-caches the app shell and caches the web font on
  first load, then serves everything from cache when there's no network.
- `index.html` is the whole app — all content and logic are inline, so there is one page
  to cache and nothing else to fetch at runtime.

> Service workers only run over **HTTPS** or **localhost** (a browser security rule), so
> opening `index.html` directly from the file system (`file://`) will **not** enable the
> offline cache. Host it (see below) and open it over `https://`.

## Hosting it

### GitHub Pages (easiest)
1. Push this folder to GitHub.
2. Repo **Settings → Pages →** deploy from the branch, root.
3. Your app will be at `https://<user>.github.io/<repo>/emergency-triage-handbook/`.

### Run locally to test
```bash
cd emergency-triage-handbook
python3 -m http.server 8000
# then open http://localhost:8000/ in a browser
```

## Updating the content

Edit the data arrays near the top of the `<script>` block in `index.html`
(`ATS`, `PAEDS`, `MHT`, `VITALS`, `LABS`, `ALS`, `NLS`, `TRAUMA`). After changing any
file, bump `CACHE_VERSION` in `sw.js` (e.g. `eth-v1` → `eth-v2`) so installed devices
pick up the new version.

## Regenerating the icons

```bash
cd icons
python3 make_icons.py   # requires Pillow:  pip install Pillow
```

## Files

| File | Purpose |
|------|---------|
| `index.html` | The entire handbook (UI, content, search). |
| `manifest.webmanifest` | PWA metadata — makes it installable. |
| `sw.js` | Service worker — offline caching. |
| `icons/` | App icons (standard, maskable, Apple touch, favicon) + generator. |
