
import { supabaseRequest } from "./_lib/supabase.js";
import { requireAdmin } from "./_lib/auth.js";
import { rateLimit } from "./_lib/rate-limit.js";

const fields=["name","symbol","mint_address","logo_url","website_url","x_url","telegram_url","description","published","featured","sort_order"];

function clean(body){
  const out={};
  for(const k of fields){
    if(k in body) out[k]=body[k];
  }
  if(out.name!=null) out.name=String(out.name).trim().slice(0,120);
  if(out.symbol!=null) out.symbol=String(out.symbol).trim().replace(/^\$/,"").slice(0,30);
  if(out.mint_address!=null) out.mint_address=String(out.mint_address).trim().slice(0,100);
  for(const k of ["logo_url","website_url","x_url","telegram_url"]){
    if(out[k]!=null){
      const value=String(out[k]).trim().slice(0,500);
      if(value && !/^https:\/\//i.test(value)) delete out[k];
      else out[k]=value;
    }
  }
  if(out.description!=null) out.description=String(out.description).trim().slice(0,800);
  if(out.published!=null) out.published=Boolean(out.published);
  if(out.featured!=null) out.featured=Boolean(out.featured);
  if(out.sort_order!=null) out.sort_order=Number.isFinite(Number(out.sort_order))?Number(out.sort_order):0;
  return out;
}

export default async function handler(req,res){
  if(!requireAdmin(req,res)) return;
  if(!rateLimit(req,res,"admin:coins",60)) return;
  try{
    if(req.method==="GET"){
      const coins=await supabaseRequest("coins?select=*&order=featured.desc,sort_order.asc,created_at.desc");
      res.status(200).json({coins}); return;
    }
    if(req.method==="POST"){
      const body=clean(req.body||{});
      if(!body.name||!body.mint_address){res.status(400).json({error:"Name and Solana mint address are required."});return;}
      if(body.featured) await supabaseRequest("coins?featured=eq.true",{method:"PATCH",body:JSON.stringify({featured:false})});
      const rows=await supabaseRequest("coins",{method:"POST",body:JSON.stringify(body)});
      res.status(201).json({coin:rows?.[0]}); return;
    }
    if(req.method==="PATCH"){
      const id=String(req.body?.id||"");
      if(!id){res.status(400).json({error:"Missing coin id."});return;}
      const body=clean(req.body||{}); delete body.id;
      if(body.featured) await supabaseRequest(`coins?featured=eq.true&id=neq.${encodeURIComponent(id)}`,{method:"PATCH",body:JSON.stringify({featured:false})});
      const rows=await supabaseRequest(`coins?id=eq.${encodeURIComponent(id)}`,{method:"PATCH",body:JSON.stringify(body)});
      res.status(200).json({coin:rows?.[0]}); return;
    }
    if(req.method==="DELETE"){
      const id=String(req.body?.id||"");
      if(!id){res.status(400).json({error:"Missing coin id."});return;}
      await supabaseRequest(`coins?id=eq.${encodeURIComponent(id)}`,{method:"DELETE"});
      res.status(200).json({ok:true}); return;
    }
    res.status(405).json({error:"Unsupported method."});
  }catch(e){
    console.error(e);
    res.status(500).json({error:e.message||"Admin database operation failed."});
  }
}
