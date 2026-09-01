import { supabaseRequest } from "./_lib/supabase.js";
import { rateLimit } from "./_lib/rate-limit.js";

export default async function handler(req,res){
  if(req.method!=="GET"){res.status(405).json({error:"Use GET."});return}
  if(!rateLimit(req,res,"report:read",60)) return;
  const id=String(req.query?.id||"").trim();
  if(!/^CC-[A-Z0-9]{5,12}$/.test(id)){res.status(400).json({error:"Invalid report ID."});return}
  try{
    const rows=await supabaseRequest(`reaction_reports?select=id,mint_address,snapshot,analysis,created_at&id=eq.${encodeURIComponent(id)}&limit=1`);
    if(!rows?.[0]){res.status(404).json({error:"Report not found."});return}
    res.setHeader("Cache-Control","s-maxage=60, stale-while-revalidate=300");
    res.status(200).json({report:rows[0]});
  }catch(e){console.error(e);res.status(503).json({error:"Public report database is unavailable."})}
}
