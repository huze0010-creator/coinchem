
import { makeSession, setSessionCookie, clearSessionCookie } from "./_lib/auth.js";
import { rateLimit } from "./_lib/rate-limit.js";

export default async function handler(req,res){
  if(req.method!=="POST"){res.status(405).json({error:"Use POST."});return;}
  if(!rateLimit(req,res,"admin:login",8)) return;
  const password=String(req.body?.password||"");
  const expected=process.env.ADMIN_PASSWORD;
  if(!expected){res.status(500).json({error:"ADMIN_PASSWORD is not configured."});return;}
  if(password!==expected){clearSessionCookie(res);res.status(401).json({error:"Incorrect password."});return;}
  setSessionCookie(res,makeSession());
  res.status(200).json({ok:true});
}
