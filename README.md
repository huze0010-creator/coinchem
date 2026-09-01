
### Gemini reliability (V22)

CoinChem retries transient Gemini 429/5xx responses with short exponential backoff. If the configured primary model remains unavailable, the backend can fall back to stable Flash models (`gemini-3.6-flash`, then `gemini-3.5-flash`). Google recommends exponential backoff for 503/429 responses, and both fallback models support structured outputs.

Set `GEMINI_MODEL=gemini-3.7-flash` for the preferred model. `GEMINI_FALLBACK_MODELS` is optional; by default V22 uses `gemini-3.6-flash,gemini-3.5-flash`.



## V20 Gemini compatibility fix

V20 removes `additionalProperties` from the legacy GenerateContent `responseSchema` payloads because the deployed Gemini endpoint rejected that schema field. Structured JSON output remains enabled with `responseMimeType: application/json`.
# $COINCHEM Website v2

A high-concept static site for **$COINCHEM — The Chemistry of Coins**.

## Included
- Animated particle field and reaction/molecule visual
- Thesis + research equation
- Periodic-table element interface
- Interactive compound-score calculator
- Reflexivity reaction loop
- Research framework graphic
- Public market-data loader using a user-supplied Solana mint
- Field-log / observation dashboard
- X/publication section
- Launch / Experiment #001 section
- Responsive mobile layout

## Before launch
1. Replace `ADD CONTRACT ADDRESS` in `index.html` with the official mint.
2. Replace the X placeholder link in `script.js` with the official account.
3. Set the official trade/explorer destination you want users to use.
4. Test the market-data loader with the real mint.
5. Verify every contract address and social link before publishing.
6. Set up the AI pitch analyzer (see below) if you want that tab live.

## Deploy
This is a static site (`index.html`, `style.css`, `script.js`, `assets/`)
plus one serverless function (`api/analyze.js`) that powers the "Analyze
a Pitch" tab in the Reaction Engine. Deploy the whole folder to Vercel —
either connect the repo in the Vercel dashboard, or from this folder:
```
npm install -g vercel   # once
vercel                  # preview deploy
vercel --prod           # production deploy
```
No build step is required; Vercel serves the static files and turns
`api/analyze.js` into a serverless function automatically.

### AI pitch analyzer setup (one-time)
The "Analyze a Pitch" tab calls Gemini through `api/analyze.js`, which
needs your own Google Gemini API key. The key lives only on the server —
it's never sent to the browser.
1. Get a key at Google AI Studio (Create API key).
2. In your Vercel project → **Settings → Environment Variables**, add:
   `GEMINI_API_KEY` = your key (all environments).
3. Redeploy so the function can see it (`vercel --prod`, or push a commit
   if you're connected to Git).
4. Test it live by running a pitch through the tab.

Until this is set up, the rest of the site works fine — only that one
tab will show "Analysis is temporarily unavailable."

**Cost & abuse notes:** every analysis is a real (small) API call, and
the tab is public, so anyone visiting can use it. Built in already: a
~600-word input cap and an 8-second cooldown between runs per visitor.
If the site gets meaningful traffic and you want stronger protection
(per-IP rate limiting), the common next step is adding Upstash Redis or
similar — worth doing before the link gets widely shared, not required
to launch.

## Important
The model score is conceptual and should not be presented as a price predictor or expected-return guarantee.


### Gemini API note
The pitch analyzer now uses Google Gemini server-side. Put `GEMINI_API_KEY` in Vercel Environment Variables; never paste the key into `script.js` or `index.html`. Google documents environment-variable setup and server-side API-key usage here: https://ai.google.dev/gemini-api/docs/api-key

### V3 upgrades
- **Compare Compounds:** compare two Solana mint addresses using public Dexscreener market observations.
- **Reaction History:** save local observations in the visitor's browser and review recent score/liquidity/volume snapshots.
- **Gemini analyzer:** the pitch-analysis endpoint now calls Gemini instead of Anthropic.


## V4 — Shared Admin / Public Coin Database

This version adds a real cross-device publishing system.

### Architecture
- Public site: `index.html`
- Admin: `/admin.html`
- Public read API: `/api/coins.js`
- Admin auth: `/api/admin-login.js`
- Admin CRUD: `/api/admin-coins.js`
- Database: Supabase Postgres
- Market data: existing DexScreener loader
- AI: existing server-side Gemini endpoint

### One-time Supabase setup
1. Create a Supabase project.
2. Open **SQL Editor**.
3. Run `SUPABASE_SCHEMA.sql`.
4. In Supabase project settings, copy:
   - Project URL
   - service-role key
5. In Vercel → Project → Settings → Environment Variables add:
   - `SUPABASE_URL` = your Supabase project URL
   - `SUPABASE_SECRET_KEY` = your Supabase `sb_secret_...` secret key
   - `ADMIN_PASSWORD` = a strong private admin password
   - `ADMIN_SESSION_SECRET` = a long random secret (recommended)
   - keep your existing `GEMINI_API_KEY`
6. Redeploy.

### How publishing works
Open `/admin.html` on your phone or computer, enter the admin password, and add a compound. It is stored in Supabase, not localStorage. Any visitor opening the main website from another phone/PC receives the same published list from `/api/coins`.

Mark one coin **FEATURED** and it becomes the public site's featured compound and updates the official mint/trade CTA on the page.

### Security
Never put `SUPABASE_SECRET_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `ADMIN_PASSWORD`, or `ADMIN_SESSION_SECRET` into `script.js`, `index.html`, or any client-side code. They must remain Vercel server environment variables.

The public API only returns rows where `published=true`. Admin writes require the HttpOnly admin session cookie.

### Important
The current market loader still uses DexScreener's public endpoint from the browser. The new database is for shared project content/configuration; it does not magically make third-party market data permanent. Live price/liquidity/volume should remain live.


## V4.1 deployment fix
If Vercel previously showed `Function Runtimes must have a valid version`, V4.1 removes the explicit `runtime` declaration from `vercel.json` and pins Node.js 22 through `package.json`. This follows Vercel's recommended approach for Node version configuration.


## V14 — Verified Research Platform

New routes:
- `POST /api/research` — public Solana snapshot + server-side Gemini structured analysis.
- `POST /api/reaction` — stores a shareable report in Supabase.
- `GET /api/report?id=CC-...` — retrieves a public report.
- `/reaction.html?id=CC-...` — shareable report page.

Required Vercel environment variables:
- `GEMINI_API_KEY`
- `GEMINI_MODEL` (optional; defaults to `gemini-3.7-flash`)
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`

Run the `SUPABASE_SCHEMA.sql` before enabling public report publishing.

The browser does not contain the Gemini secret. The research endpoint sends the evidence snapshot to Gemini from the server. Gemini structured output is constrained to the research-report schema, and the app should still validate the returned values before displaying them.

### V15 security changes

- Uses Supabase's modern `SUPABASE_SECRET_KEY` (`sb_secret_...`) for server-side REST calls. The legacy `SUPABASE_SERVICE_ROLE_KEY` remains a temporary fallback during migration.
- Adds best-effort per-instance rate limiting to public research, report publishing, and report reads.
- Hashes the client IP before using it as the in-memory rate-limit key.
- Caps user-supplied thesis/evidence and validates report IDs before database access.
- Keeps Gemini and Supabase secrets server-side only.

For Vercel, add `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, and optionally `RATE_LIMIT_SALT`. Redeploy after changing environment variables.


## V16 — Viral Research Engine

V16 focuses on first-visit clarity and shareability without turning CoinChem into a price-prediction product.

New:
- 10-second hero explanation with three clear paths: Analyze, Compare, Share.
- One-tap demo reaction that populates the Reaction Engine with a sample compound.
- Public Evidence Board showing recent published research observations.
- Research-card image generator for published reports.
- One-tap X sharing for public research reports.
- Stronger evidence-first positioning and clearer distinction between observation and prediction.

New server route:
- `GET /api/leaderboard` — returns a sanitized list of recent public reaction reports for the Evidence Board.

The Evidence Board intentionally uses the word "observations" rather than "leaderboard" because confidence in an evidence-backed interpretation is not a prediction of token performance.


## Gemini 3.7 compatibility fix
The research endpoint no longer sends deprecated temperature sampling parameters to Gemini 3.7 Flash. The endpoint also returns a safe diagnostic detail when Gemini rejects a request, without exposing credentials.

## V18 — Gemini 3.x compatibility hardening

V18 carries forward the V16/V17 research, sharing, Evidence Board, rate-limiting, Supabase, and Gemini improvements and additionally audits the legacy `/api/analyze` route. It now uses `gemini-3.7-flash` by default, removes deprecated sampling parameters, validates the structured response, rate-limits the pitch analyzer, and returns bounded diagnostics when Gemini rejects or returns an empty/invalid response.

Gemini 3.7 Flash requires migration away from deprecated sampling parameters such as `temperature`, `top_p`, and `top_k`, and Gemini 3.x also does not support `candidate_count`; this build avoids those parameters. See Google's current migration guidance: https://ai.google.dev/gemini-api/docs/latest-model


## V19 diagnostic fix
The Research UI now surfaces the safe Gemini API error detail returned by the server, including HTTP status and configured model name, without exposing the API key. This is intended to diagnose account/key/model/structured-output failures instead of showing only a generic error.


## V22 structured-output hardening
The research endpoint defensively parses Gemini JSON, tolerates markdown wrappers, validates the expected research object, and performs one formatting-only retry when the model response is not directly parseable. It never invents missing research facts.


## V23 production hardening

- Added the missing `/api/leaderboard` route used by the public Evidence Board.
- Hardened Gemini retries with request timeouts and shorter bounded retries.
- Uses `gemini-3.5-flash-lite` as the final default fallback.
- Removed the unnecessary `reportId` requirement from Gemini output; the server generates report IDs.
- Added schema-bound structured-output repair using a different fallback model.
- Added rate limiting to admin login and admin coin-management routes.


## V24 Gemini transport

The research and reaction AI routes use Google's Interactions API with stateless requests (`store=false`) and the current structured-output `response_format` schema. Gemini 3.7 Flash is the preferred model, with 3.6 Flash and 3.5 Flash as stable fallbacks. No new Supabase migration is required.


## V25 — Launch polish
- Mobile navigation accessibility improvements.
- Keyboard command palette (`/` or `⌘/Ctrl+K`) for fast navigation.
- Skip link and reduced-motion support.
- SEO metadata, robots.txt, sitemap.xml, web manifest and branded 404 page.
- Safer external links and stronger browser security headers.
- Share URL helper for published research reports.
- No external analytics or visitor tracking was added.

### V25 security recommendation
Set `ADMIN_SESSION_SECRET` to a separate long random value. If omitted, the admin session signer falls back to `ADMIN_PASSWORD`; the site remains functional, but a dedicated session secret is preferred.


## V26 — Self-Reaction + Culture Lab
- Adds a self-reaction launch flow for the CoinChem token using the existing research engine.
- Expands Culture Lab missions and persists completed missions locally.
- Adds a specimen-style self-test visual while preserving the existing report/share infrastructure.
- No new database migration required.


### Brand asset
The supplied CoinChem mascot is stored at `assets/coinchem-logo.png` and is used for the header, self-reaction specimen, footer, favicon, app icons, and social preview image.


### V28 reaction mascot
The CoinChem mascot now changes state dynamically with the reaction score: 0–29 Unstable, 30–49 Weak Reaction, 50–69 Investigating, 70–84 Strong Reaction, and 85–100 Peak Reaction. The same state is used in the manual engine and pitch analyzer.


### V29 Culture Lab
V29 adds eight action-oriented field missions, local progress tracking, stress-test interaction, reaction receipt sharing, and a culture loop designed to make the research framework repeatable and shareable without presenting model scores as price predictions.


### V30 final launch polish
Final UX pass: simplified mission-state handling, reliable featured-mint self-test fallback, mobile/focus polish, trust microcopy, and static asset caching.
