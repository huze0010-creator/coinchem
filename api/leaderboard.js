import { supabaseRequest } from "./_lib/supabase.js";
import { rateLimit } from "./_lib/rate-limit.js";

function safeAnalysis(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return {};
  return {
    summary: String(value.summary || "").slice(0, 800),
    confidence: Number.isFinite(Number(value.confidence)) ? Math.max(0, Math.min(100, Math.round(Number(value.confidence)))) : null,
    dominantSignal: String(value.dominantSignal || "").slice(0, 240),
    limitingSignal: String(value.limitingSignal || "").slice(0, 240)
  };
}

export default async function handler(req, res) {
  if (req.method !== "GET") {
    res.status(405).json({ error: "Use GET." });
    return;
  }
  if (!rateLimit(req, res, "leaderboard:read", 60)) return;

  try {
    const rows = await supabaseRequest(
      "reaction_reports?select=id,mint_address,analysis,created_at&order=created_at.desc&limit=30"
    );
    const reports = (Array.isArray(rows) ? rows : []).map(row => ({
      id: String(row.id || "").slice(0, 32),
      mint_address: String(row.mint_address || "").slice(0, 100),
      analysis: safeAnalysis(row.analysis),
      created_at: row.created_at || null
    }));
    res.setHeader("Cache-Control", "s-maxage=30, stale-while-revalidate=120");
    res.status(200).json({ reports });
  } catch (e) {
    console.error("Leaderboard error:", e);
    res.status(503).json({ error: "Public research board is temporarily unavailable." });
  }
}
