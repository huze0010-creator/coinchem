import { supabaseRequest } from "./_lib/supabase.js";
import { rateLimit } from "./_lib/rate-limit.js";

function makeId(){return "CC-"+Math.random().toString(36).slice(2,10).toUpperCase()}

function cleanSnapshot(snapshot) {
  if (!snapshot || typeof snapshot !== "object") return null;
  const out = { ...snapshot };
  for (const key of Object.keys(out)) {
    if (typeof out[key] === "string") out[key] = out[key].slice(0, 2000);
  }
  return out;
}

function cleanAnalysis(analysis) {
  if (!analysis || typeof analysis !== "object") return null;
  const out = { ...analysis };
  out.summary = String(out.summary || "").slice(0, 1600);
  out.dominantSignal = String(out.dominantSignal || "").slice(0, 500);
  out.limitingSignal = String(out.limitingSignal || "").slice(0, 500);
  out.confidence = Math.max(0, Math.min(100, Number(out.confidence) || 0));
  out.evidenceGaps = Array.isArray(out.evidenceGaps) ? out.evidenceGaps.slice(0,8).map(x=>String(x).slice(0,500)) : [];
  out.researchQuestions = Array.isArray(out.researchQuestions) ? out.researchQuestions.slice(0,8).map(x=>String(x).slice(0,500)) : [];
  return out;
}

export default async function handler(req,res){
  if(req.method!=="POST"){res.status(405).json({error:"Use POST."});return}
  if(!rateLimit(req,res,"reaction:publish",10)) return;
  res.setHeader("Cache-Control","no-store");
  try{
    const b=req.body||{},snapshot=cleanSnapshot(b.snapshot),analysis=cleanAnalysis(b.analysis);
    if(!snapshot?.mint||!analysis?.summary){res.status(400).json({error:"Snapshot and analysis are required."});return}
    const id=/^CC-[A-Z0-9]{5,12}$/.test(String(analysis.reportId||"")) ? analysis.reportId : makeId();
    const rows=await supabaseRequest("reaction_reports",{
      method:"POST",
      body:JSON.stringify({id,mint_address:String(snapshot.mint).slice(0,100),snapshot,analysis,created_at:new Date().toISOString()})
    });
    res.status(200).json({id,url:"/reaction.html?id="+encodeURIComponent(id),row:Array.isArray(rows)?rows[0]:rows});
  }catch(e){console.error(e);res.status(503).json({error:"Public reports require the Supabase reaction_reports table and server environment variables."})}
}
