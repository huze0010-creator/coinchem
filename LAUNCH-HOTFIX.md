# CoinChem V31 Launch Hotfix

## What was fixed
- Gemini structured-output calls now have a compatibility fallback to the still-supported `generateContent` transport when the Interactions API returns non-JSON text.
- `/api/analyze` now tolerates BOM/markdown JSON wrappers and gives a more useful diagnostic if both transports fail.
- The admin AI panel now calls the current `/api/research` structured-analysis route instead of sending an incompatible payload to `/api/analyze`.
- Version bumped to 1.31.0.

## Vercel environment variables
Set these on the production deployment and redeploy:
- `GEMINI_API_KEY`
- `GEMINI_MODEL=gemini-3.7-flash`
- `GEMINI_FALLBACK_MODELS=gemini-3.6-flash,gemini-3.5-flash`
- `SUPABASE_URL`
- `SUPABASE_SECRET_KEY` using a current `sb_secret_...` key
- `RATE_LIMIT_SALT`
- `ADMIN_SESSION_SECRET`

### If the log still says `JWT issued at future`
That is a Supabase credential/time-validation problem, not a Gemini credit problem. Make sure `SUPABASE_SECRET_KEY` is the current `sb_secret_...` key from Supabase. If only an old JWT-style `SUPABASE_SERVICE_ROLE_KEY` is present, rotate/re-copy the current server key, update the Vercel environment variable, and redeploy.

## After deploying
1. Open the Reaction Engine.
2. Use **Analyze a Pitch** with a 6+ word pitch.
3. Confirm `/api/analyze` returns the 11 numeric fields.
4. Test the Research/Gemini panel separately.
