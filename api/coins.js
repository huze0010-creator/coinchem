
import { supabaseRequest } from "./_lib/supabase.js";

export default async function handler(req,res){
  if(req.method!=="GET"){
    res.status(405).json({error:"Use GET."}); return;
  }
  try{
    const coins=await supabaseRequest("coins?select=id,name,symbol,mint_address,logo_url,website_url,x_url,telegram_url,description,published,featured,sort_order,created_at,updated_at&published=eq.true&order=featured.desc,sort_order.asc,created_at.desc");
    res.setHeader("Cache-Control","s-maxage=30, stale-while-revalidate=120");
    res.status(200).json({coins});
  }catch(e){
    console.error(e);
    res.status(503).json({error:"Public coin database is not configured or is temporarily unavailable."});
  }
}
