const $=s=>document.querySelector(s);
$("#year").textContent=new Date().getFullYear();

/* ============================================================
   SITE CONFIG
   The public site now reads the active/featured compound from the
   shared CoinChem database. A local fallback remains for first boot.
   ============================================================ */
const CONFIG={
  MINT_ADDRESS:"",
  X_URL:"https://x.com/coinchemistry"
};
/* ============================================================ */


/* Shared CoinChem database ------------------------------------------------
   The browser only reads public published coins. Admin writes happen
   server-side through /api/admin/* and require the admin session cookie.
-------------------------------------------------------------------------- */
let PUBLIC_COINS=[];
function shortMint(mint){
  if(!mint) return "—";
  return mint.length>14 ? mint.slice(0,7)+"…"+mint.slice(-6) : mint;
}
function escapeHTML(s){
  return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function tradeFor(mint){ return mint ? "https://dexscreener.com/solana/"+encodeURIComponent(mint) : "#"; }

async function loadPublicCoins(){
  const catalog=$("#coinCatalog"), notice=$("#catalogNotice");
  try{
    const r=await fetch("/api/coins",{headers:{"accept":"application/json"}});
    const data=await r.json();
    if(!r.ok) throw new Error(data.error||"Could not load coins");
    PUBLIC_COINS=Array.isArray(data.coins)?data.coins:[];
    renderPublicCoins();
    notice.textContent=`PUBLIC DATABASE · ${PUBLIC_COINS.length} PUBLISHED COMPOUND${PUBLIC_COINS.length===1?"":"S"} · SYNCED ACROSS DEVICES`;
    const featured=PUBLIC_COINS.find(c=>c.featured)||PUBLIC_COINS[0];
    if(featured) applyFeaturedCoin(featured);
  }catch(e){
    console.warn("CoinChem public database unavailable:",e);
    catalog.innerHTML='<div class="catalog-loading">DATABASE NOT CONFIGURED YET — THE ORIGINAL RESEARCH LAB IS STILL AVAILABLE.</div>';
    notice.textContent="LOCAL RESEARCH MODE · add Supabase environment variables to enable shared publishing.";
  }
}
function applyFeaturedCoin(c){
  $("#featuredName").textContent=(c.name||"Unnamed compound")+" "+(c.symbol?"$"+c.symbol:"");
  $("#featuredDescription").textContent=c.description||"Published through the CoinChem Lab.";
  $("#featuredSymbol").textContent=c.symbol?"$"+c.symbol:"COMPOUND";
  $("#featuredMint").textContent=shortMint(c.mint_address);
  $("#featuredSite").href=c.website_url||"#";
  $("#featuredSite").style.display=c.website_url?"inline-flex":"none";
  $("#featuredTrade").href=tradeFor(c.mint_address);
  const art=$("#featuredArt");
  if(c.logo_url){
    art.innerHTML=`<img src="${escapeHTML(c.logo_url)}" alt="${escapeHTML(c.name||"Coin")} logo" loading="lazy">`;
  }else{
    art.innerHTML=`<span>${escapeHTML((c.symbol||c.name||"◉").slice(0,5))}</span>`;
  }
  setContract(c.mint_address);
  if(c.x_url) $("#xlink").href=c.x_url;
}
function renderPublicCoins(){
  const catalog=$("#coinCatalog");
  if(!PUBLIC_COINS.length){
    catalog.innerHTML='<div class="catalog-loading">NO PUBLISHED COMPOUNDS YET.</div>';
    return;
  }
  catalog.innerHTML=PUBLIC_COINS.map(c=>{
    const logo=c.logo_url
      ? `<img src="${escapeHTML(c.logo_url)}" alt="" loading="lazy">`
      : `<span class="coin-placeholder">${escapeHTML((c.symbol||"◉").slice(0,4))}</span>`;
    return `<article class="coin-card">
      <div class="coin-card-top">${logo}<div><small>${c.featured?"FEATURED · ":""}PUBLISHED COMPOUND</small><h3>${escapeHTML(c.name||"Unnamed")}</h3><b>${escapeHTML(c.symbol?"$"+c.symbol:"—")}</b></div></div>
      <p>${escapeHTML(c.description||"No description supplied.")}</p>
      <code>${escapeHTML(shortMint(c.mint_address))}</code>
      <div class="coin-card-actions">
        <a href="${escapeHTML(tradeFor(c.mint_address))}" target="_blank" rel="noopener">MARKET ↗</a>
        ${c.website_url?`<a href="${escapeHTML(c.website_url)}" target="_blank" rel="noopener">SITE ↗</a>`:""}
        ${c.x_url?`<a href="${escapeHTML(c.x_url)}" target="_blank" rel="noopener">X ↗</a>`:""}
      </div>
    </article>`;
  }).join("");
}
loadPublicCoins();

/* Particle field */
const cv=$("#particles"),ctx=cv.getContext("2d");let pts=[];
function resize(){cv.width=innerWidth;cv.height=innerHeight;pts=Array.from({length:90},()=>({x:Math.random()*cv.width,y:Math.random()*cv.height,r:Math.random()*1.6+.2,v:(Math.random()-.5)*.18}))}
function particles(){ctx.clearRect(0,0,cv.width,cv.height);for(const p of pts){p.y+=p.v;if(p.y<0)p.y=cv.height;if(p.y>cv.height)p.y=0;ctx.beginPath();ctx.arc(p.x,p.y,p.r,0,Math.PI*2);ctx.fillStyle="rgba(138,181,142,.65)";ctx.fill()}requestAnimationFrame(particles)}
addEventListener("resize",resize);resize();particles();

/* Calculator */
const names=[["I","Identity"],["N","Narrative"],["D","Distribution"],["C","Community"],["L","Liquidity"],["M","Meme propagation"],["T","Timing"],["R","Reflexivity"],["F","Friction"],["E","Extraction"],["H","Entropy"]];
const values={I:72,N:78,D:65,C:70,L:62,M:84,T:68,R:55,F:20,E:12,H:18};
const container=$("#sliders");
names.forEach(([key,name])=>{
  const row=document.createElement("div");row.className="slider-row";
  row.innerHTML=`<label>${key} · ${name}</label><input type="range" min="0" max="100" value="${values[key]}" data-key="${key}"><output>${values[key]}</output>`;
  container.appendChild(row);
});

/* Shared reaction formula — the single source of truth used by both the
   manual sliders and the pitch analyzer below, so every score on the
   page is produced by the identical equation.
   NOTE: this used to multiply all seven positive dimensions together,
   which meant any single weak dimension (e.g. a low Distribution score)
   could crater an otherwise strong pitch toward 0. It's now a weighted
   average, so one weak spot pulls the score down proportionally instead
   of near-erasing it. Friction/Extraction/Entropy still act as a real
   penalty on top — a genuinely hype-only/scammy pitch can still land
   near 0 — and Reflexivity is still a bonus on top of the base. */
const POSITIVE_KEYS=["I","N","D","C","L","M","T"];
function reactionScore(v){
  const base=POSITIVE_KEYS.reduce((sum,k)=>sum+v[k],0)/POSITIVE_KEYS.length;
  const reflexBonus=base*(v.R/100)*.15;
  const penalty=.35*v.F+.35*v.E+.30*v.H;
  return Math.max(0,Math.min(100,base+reflexBonus-penalty));
}
function stateFor(s){
  if(s>=85)return["PEAK REACTION","Exceptional alignment across the observed dimensions. Powerful reaction detected.","peak"];
  if(s>=70)return["STRONG REACTION","Good alignment across key dimensions, with evidence worth investigating further.","strong"];
  if(s>=50)return["INVESTIGATING","Mixed signals are present. More evidence is needed before drawing conclusions.","investigating"];
  if(s>=30)return["WEAK REACTION","Limited evidence or low alignment. Treat the observation cautiously.","weak"];
  return["UNSTABLE","Very low reaction or conflicting evidence. The compound needs stronger support.","unstable"];
}
function updateMascot(prefix,s){
  const [, , key]=stateFor(s);
  const img=document.querySelector("#"+prefix+"Mascot");
  const label=document.querySelector("#"+prefix+"MascotState");
  if(img) img.src="/assets/mascot-"+key+".png";
  if(label) label.textContent=key.toUpperCase();
  const wrap=img?.closest(".score-with-mascot");
  if(wrap) wrap.dataset.mascotState=key;
}
function setRing(ring,s){ring.style.setProperty("--pct",s)}

function calc(){
  const v={};container.querySelectorAll("input").forEach(i=>v[i.dataset.key]=+i.value);
  const s=reactionScore(v);
  $("#score").textContent=s.toFixed(0);$("#scoreText").textContent="COMPOUND SCORE "+s.toFixed(1);
  const[state,desc]=stateFor(s);
  $("#state").textContent=state;$("#stateDesc").textContent=desc;
  updateMascot("score",s);
  setRing($("#scoreRing"),s);
}
container.addEventListener("input",e=>{if(e.target.matches("input")){e.target.nextElementSibling.value=e.target.value;calc()}});calc();
container.addEventListener("input",()=>{
  const s=Number(document.querySelector("#score")?.textContent||100);
  if(s<30 && !missionState.stress) completeMission("stress","STRESS TEST PASSED ✓");
  updateReceipt();
});


/* Mode tabs: manual sliders vs pitch analyzer */
document.querySelectorAll(".mode-tabs .tab").forEach(btn=>{
  btn.addEventListener("click",()=>{
    document.querySelectorAll(".mode-tabs .tab").forEach(b=>b.classList.remove("active"));
    btn.classList.add("active");
    const analyze=btn.dataset.mode==="analyze";
    $("#manualMode").style.display=analyze?"none":"block";
    $("#analyzeMode").style.display=analyze?"block":"none";
    $("#calcTop").style.display=analyze?"none":"flex";
  });
});

/* Pitch analyzer — sends the pitch to /api/analyze, a Vercel serverless
   function you deploy alongside this site (see api/analyze.js and the
   README). That function calls Gemini and returns ONLY the 11 numeric
   variables below — never freeform text — so nothing a visitor types
   into the pitch box can make its way onto the page verbatim. Those
   numbers run through the exact same reactionScore() formula used
   everywhere else on the site. The "signal" tags below are drawn from a
   fixed label list keyed off the numbers, for the same reason — never
   raw model text. */
const POSITIVE_TAGS={I:"Clear identity",N:"Coherent narrative",D:"Concrete distribution plan",C:"Community structure",L:"Liquidity mechanics described",M:"Genuine meme hook",T:"Timing awareness",R:"Described feedback loop"};
const FRICTION_TAGS={F:"Vague / low on substance",E:"Overpromising language",H:"Urgency or hype-cycle risk"};

let pitchBusy=false;
$("#runPitch").addEventListener("click",async()=>{
  if(pitchBusy)return;
  const coinName=$("#pitchCoin").value.trim();
  const text=$("#pitchText").value;
  const words=text.trim().split(/[\s/,]+/).filter(Boolean);
  if(words.length<6){
    $("#pitchInsufficient").textContent="Not enough to go on yet — add a bit more about what backs the coin (mechanism, distribution, community, timing) and run it again.";
    $("#pitchInsufficient").style.display="block";
    $("#pitchResult").style.display="none";
    return;
  }
  $("#pitchInsufficient").style.display="none";
  const btn=$("#runPitch"),label=btn.textContent;
  pitchBusy=true;btn.disabled=true;btn.textContent="REACTING…";
  try{
    const r=await fetch("/api/analyze",{
      method:"POST",
      headers:{"content-type":"application/json"},
      body:JSON.stringify({coinName,pitchText:text})
    });
    const data=await r.json();
    if(!r.ok||data.error)throw new Error(data.error||"Request failed");
    if(data.insufficient){
      $("#pitchInsufficient").textContent="Not enough to go on yet — add a bit more about what backs the coin and run it again.";
      $("#pitchInsufficient").style.display="block";
      $("#pitchResult").style.display="none";
      return;
    }
    const v=data.v,s=reactionScore(v);
    $("#pScore").textContent=s.toFixed(0);
    const[state,desc]=stateFor(s);
    $("#pState").textContent=(coinName?coinName.toUpperCase()+" · ":"")+state; updateMascot("pitch",s);
    $("#pStateDesc").textContent=desc;
    setRing($("#pitchRing"),s);
    $("#elementBars").innerHTML=names.map(([key,name])=>{
      const val=v[key],friction=["F","E","H"].includes(key);
      return `<div class="bar-row${friction?" friction":""}"><div class="bar-label"><span>${key} · ${name}</span><span>${val.toFixed(0)}</span></div><div class="bar-track"><div class="bar-fill" style="width:${val}%"></div></div></div>`;
    }).join("");
    const green=["I","N","D","C","L","M","T","R"].filter(k=>v[k]>=60).map(k=>POSITIVE_TAGS[k]);
    const red=["F","E","H"].filter(k=>v[k]>=45).map(k=>FRICTION_TAGS[k]);
    const tags=green.map(t=>`<span class="signal-tag">${t}</span>`).join("")+red.map(t=>`<span class="signal-tag red">${t}</span>`).join("");
    $("#pitchSignals").innerHTML=tags||`<span class="signal-tag">No strong signals detected</span>`;
    $("#pitchResult").style.display="block";
  }catch(e){
    console.error("Pitch analysis failed:",e);
    $("#pitchResult").style.display="none";
    $("#pitchInsufficient").textContent="Analysis is temporarily unavailable — please try again in a moment.";
    $("#pitchInsufficient").style.display="block";
  }finally{
    let wait=8;
    const tick=setInterval(()=>{
      wait--;
      if(wait<=0){clearInterval(tick);pitchBusy=false;btn.disabled=false;btn.textContent=label}
      else{btn.textContent=`WAIT ${wait}s…`}
    },1000);
  }
});

/* Public market-data loader: tries Dexscreener's public pair endpoint.
   The mint is supplied by the user; never hard-code an address here. */
$("#load").addEventListener("click",async()=>{
  const mint=$("#mint").value.trim();if(!mint)return;
  $("#dataNotice").textContent="QUERYING PUBLIC MARKET DATA…";
  try{
    const r=await fetch("https://api.dexscreener.com/latest/dex/tokens/"+encodeURIComponent(mint));
    const j=await r.json();const pairs=j.pairs||[];
    if(!pairs.length)throw new Error("No indexed pair found.");
    pairs.sort((a,b)=>(b.liquidity?.usd||0)-(a.liquidity?.usd||0));
    const p=pairs[0],li=p.liquidity?.usd||0,vol=p.volume?.h24||0,ch=p.priceChange?.h24||0;
    $("#price").textContent=p.priceUsd?"$"+Number(p.priceUsd).toLocaleString(undefined,{maximumFractionDigits:8}):"—";
    $("#liq").textContent=li?"$"+compact(li):"—";$("#vol").textContent=vol?"$"+compact(vol):"—";$("#chg").textContent=(ch>=0?"+":"")+Number(ch).toFixed(2)+"%";
    $("#dataNotice").textContent=`LIVE INDEXED PAIR · ${p.dexId||"DEX"} · ${p.baseToken?.symbol||"$COINCHEM"}`;
    $("#fieldlog").innerHTML=`<li>Pair: ${p.baseToken?.symbol||"unknown"} / ${p.quoteToken?.symbol||"unknown"}</li><li>Liquidity source: ${p.dexId||"unknown"}</li><li>Pair address: ${p.pairAddress||"not supplied"}</li>`;
    if(p.pairAddress&&p.chainId){loadLiveChart(p.chainId,p.pairAddress)}else{showPlaceholderChart()}
    const chUp=ch>=0;
    setTicker([
      [`◉ $COINCHEM · $${$("#price").textContent.replace("$","")}`],
      [`${chUp?"▲":"▼"} 24H ${(chUp?"+":"")+Number(ch).toFixed(2)}%`,chUp?"":"gold"],
      [`LIQUIDITY ${$("#liq").textContent}`],
      [`24H VOLUME ${$("#vol").textContent}`],
      ["⚠ VERIFY THE OFFICIAL MINT BEFORE TRADING","gold"]
    ]);
  }catch(e){
    $("#dataNotice").textContent="NO INDEXED PAIR FOUND — verify the mint address and launch status.";
    $("#price").textContent=$("#liq").textContent=$("#vol").textContent=$("#chg").textContent="—";
    showPlaceholderChart();
    $("#tickerTrack").innerHTML=tickerDefault;
  }
});
function compact(n){if(n>=1e9)return "$"+(n/1e9).toFixed(2)+"B";if(n>=1e6)return "$"+(n/1e6).toFixed(2)+"M";if(n>=1e3)return "$"+(n/1e3).toFixed(1)+"K";return "$"+n.toFixed(0)}

/* Real market chart: embeds Dexscreener's own live chart widget for the
   actual pair address, so it reflects genuine price action instead of a
   simulated line. Falls back to a neutral placeholder when no real pair
   is loaded yet. */
function loadLiveChart(chainId,pairAddress){
  $("#chartLabel").textContent="LIVE MARKET FEED";
  $("#chartWrap").innerHTML=`<iframe src="https://dexscreener.com/${encodeURIComponent(chainId)}/${encodeURIComponent(pairAddress)}?embed=1&theme=dark&trades=0&info=0" loading="lazy" title="Live market chart"></iframe>`;
}
function showPlaceholderChart(){
  $("#chartLabel").textContent="MARKET FEED";
  $("#chartWrap").innerHTML=`<div class="gridlines"></div><canvas id="chart"></canvas>`;
  const c=$("#chart"),x=c.getContext("2d"),w=c.width=c.clientWidth*devicePixelRatio,h=c.height=c.clientHeight*devicePixelRatio;
  x.scale(devicePixelRatio,devicePixelRatio);const W=c.clientWidth,H=c.clientHeight;
  x.strokeStyle="#3a4038";x.lineWidth=1.5;x.beginPath();x.moveTo(0,H*.62);x.lineTo(W,H*.62);x.stroke();
  x.fillStyle="#575d56";x.font="11px monospace";x.fillText("No live pair loaded yet",14,H*.62-12);
}

/* Contract controls */
function setContract(address){
  $("#contract").textContent=address;
  const tradeUrl="https://dexscreener.com/solana/"+address;
  $("#trade").href=tradeUrl;
  // Once the official mint is live, every "Buy" CTA (nav, hero, floating)
  // should jump straight to the trade page instead of just scrolling down.
  document.querySelectorAll(".buy-cta").forEach(el=>{el.href=tradeUrl;el.target="_blank";el.rel="noopener"});
}
window.setContract=setContract;

/* Ticker: shows promo/safety messages by default; swaps to a live price
   readout (looped, seamless) once real market data is loaded. */
const tickerDefault=$("#tickerTrack").innerHTML;
function setTicker(items){
  const html=items.map(([text,cls])=>`<span${cls?` class="${cls}"`:""}>${text}</span>`).join("");
  $("#tickerTrack").innerHTML=html+html; // duplicated once for the seamless loop
}
window.copyMint=()=>{
  const addr=$("#contract").textContent.trim();
  if(!addr||addr==="ADD CONTRACT ADDRESS"){alert("No official mint set yet.");return}
  navigator.clipboard?.writeText(addr);alert("Official mint copied.")
};


/* ============================================================
   V3: PUBLIC COMPARISON + LOCAL REACTION HISTORY
   These features use public Dexscreener market data only.
   Nothing is uploaded to the site. History stays in this browser.
   ============================================================ */
async function fetchPair(mint){
  const r=await fetch("https://api.dexscreener.com/latest/dex/tokens/"+encodeURIComponent(mint));
  if(!r.ok) throw new Error("Market data request failed");
  const j=await r.json();
  const pairs=j.pairs||[];
  if(!pairs.length) throw new Error("No indexed pair found");
  pairs.sort((a,b)=>(b.liquidity?.usd||0)-(a.liquidity?.usd||0));
  return pairs[0];
}
function money(n){return n?"$"+compact(n).replace(/^\$/,"$"):"—"}
function pct(n){return Number.isFinite(+n)?((+n>=0?"+":"")+Number(n).toFixed(2)+"%"):"—"}

async function runCompare(){
  const a=$("#compareA").value.trim(), b=$("#compareB").value.trim();
  if(!a||!b){$("#compareNotice").textContent="ENTER TWO SOLANA MINT ADDRESSES.";return}
  $("#compareNotice").textContent="RUNNING PUBLIC MARKET COMPARISON…";
  try{
    const [pa,pb]=await Promise.all([fetchPair(a),fetchPair(b)]);
    const render=(suffix,p)=>{
      $("#cmpSymbol"+suffix).textContent=p.baseToken?.symbol||("TOKEN "+suffix);
      $("#cmpPrice"+suffix).textContent=p.priceUsd?"$"+Number(p.priceUsd).toLocaleString(undefined,{maximumFractionDigits:8}):"—";
      $("#cmpLiq"+suffix).textContent=money(p.liquidity?.usd);
      $("#cmpVol"+suffix).textContent=money(p.volume?.h24);
      $("#cmpChg"+suffix).textContent=pct(p.priceChange?.h24);
    };
    render("A",pa);render("B",pb);
    const la=pa.liquidity?.usd||0,lb=pb.liquidity?.usd||0,va=pa.volume?.h24||0,vb=pb.volume?.h24||0;
    const leader=(la+va)>(lb+vb)?"A":"B";
    $("#compareNotice").textContent=`LIVE INDEXED PAIRS · ${pa.dexId||"DEX"} vs ${pb.dexId||"DEX"}`;
    $("#compareResult").textContent=`OBSERVATION: TOKEN ${leader} currently has the stronger combined liquidity + 24H volume footprint. This is a market snapshot, not a quality or future-performance prediction.`;
  }catch(e){
    $("#compareNotice").textContent="COULD NOT FIND AN INDEXED PAIR — verify both mint addresses.";
    $("#compareResult").textContent="No comparison available.";
  }
}
$("#compareRun")?.addEventListener("click",runCompare);

const HISTORY_KEY="coinchem_reaction_history_v1";
function getHistory(){try{return JSON.parse(localStorage.getItem(HISTORY_KEY)||"[]")}catch{return[]}}
function renderHistory(){
  const list=$("#historyList"); if(!list)return;
  const h=getHistory();
  $("#historyCount").textContent=`${h.length} OBSERVATION${h.length===1?"":"S"}`;
  if(!h.length){list.innerHTML="<span>No observations saved yet.</span>";return}
  list.innerHTML=h.slice(-12).reverse().map(x=>`<div class="history-row"><span>${new Date(x.time).toLocaleString()}</span><b>${x.symbol||"UNKNOWN"}</b><span>SCORE ${x.score??"—"}</span><span>LIQ ${x.liq||"—"}</span><span>VOL ${x.vol||"—"}</span></div>`).join("");
}
$("#saveObservation")?.addEventListener("click",()=>{
  const mint=$("#mint").value.trim();
  const score=$("#score")?.textContent||"—";
  if(!mint){$("#historyNotice").textContent="Load a mint address first.";return}
  const history=getHistory();
  history.push({
    time:Date.now(),
    mint,
    symbol:$("#dataNotice").textContent.match(/·\s*([A-Z0-9_$-]+)/)?.[1]||"$COINCHEM",
    score,
    liq:$("#liq").textContent,
    vol:$("#vol").textContent,
    price:$("#price").textContent
  });
  localStorage.setItem(HISTORY_KEY,JSON.stringify(history.slice(-50)));
  $("#historyNotice").textContent="Observation saved locally.";
  renderHistory();
});
renderHistory();

/* Apply CONFIG: official mint + official X account */
if(CONFIG.MINT_ADDRESS){
  setContract(CONFIG.MINT_ADDRESS);
  $("#mint").value=CONFIG.MINT_ADDRESS;
  $("#load").click(); // auto-pull live data for the official mint on page load
}
if(CONFIG.X_URL){
  $("#xlink").href=CONFIG.X_URL;
}else{
  $("#xlink").removeAttribute("target");
  $("#xlink").href="#";
  $("#xlink").addEventListener("click",e=>{e.preventDefault();alert("Official X account not set yet — add X_URL in script.js CONFIG.")});
}


/* Shared catalog is the source of truth for the public site.
   If no database is configured, keep the existing research interface usable. */

/* V5 interaction polish: mobile nav + scroll reveals + accessible button focus. */
const menuBtn=document.querySelector('.menu');
if(menuBtn){
  const mobile=document.createElement('div');
  mobile.className='mobile-nav';
  mobile.innerHTML=[...document.querySelectorAll('.nav nav a')].map(a=>`<a href="${a.getAttribute('href')}">${escapeHTML(a.textContent)}</a>`).join('')+`<a class="cta-buy" href="#experiment">ENTER THE EXPERIMENT</a>`;
  document.body.appendChild(mobile);
  menuBtn.addEventListener('click',()=>mobile.classList.toggle('open'));
  mobile.addEventListener('click',e=>{if(e.target.matches('a'))mobile.classList.remove('open')});
}
const revealItems=document.querySelectorAll('.reveal');
if('IntersectionObserver' in window){
  const io=new IntersectionObserver(entries=>entries.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{threshold:.08,rootMargin:'0px 0px -40px'});
  revealItems.forEach(el=>io.observe(el));
}else revealItems.forEach(el=>el.classList.add('in'));

/* V29 culture lab: missions are actions first, completion second. */
const MISSION_KEY="coinchem_missions_v2";
const missionState=(()=>{try{return JSON.parse(localStorage.getItem(MISSION_KEY)||"{}")}catch{return{}}})();
function saveMissions(){localStorage.setItem(MISSION_KEY,JSON.stringify(missionState))}
function missionProgress(){
  const keys=[...document.querySelectorAll(".mission-card")].map(c=>c.dataset.mission);
  const done=keys.filter(k=>missionState[k]).length;
  const pct=keys.length?Math.round(done/keys.length*100):0;
  const bar=document.querySelector("#missionProgressBar"), txt=document.querySelector("#missionProgressText");
  if(bar)bar.style.width=pct+"%";
  if(txt)txt.textContent=`${done} / ${keys.length} COMPLETE`;
}
function completeMission(key,label="COMPLETED ✓"){
  missionState[key]=true;saveMissions();
  const card=document.querySelector(`.mission-card[data-mission="${key}"]`);
  if(card){card.classList.add("done");const b=card.querySelector(".mission-btn");if(b)b.textContent=label}
  missionProgress();
}
function missionScroll(id){
  const el=document.getElementById(id);
  if(el)el.scrollIntoView({behavior:"smooth",block:"start"});
}
document.querySelectorAll(".mission-card").forEach(card=>{
  const key=card.dataset.mission, btn=card.querySelector(".mission-btn"), action=btn?.dataset.action;
  if(missionState[key]){card.classList.add("done");if(btn)btn.textContent="COMPLETED ✓"}
  btn?.addEventListener("click",()=>{
    if(action==="element"){missionScroll("elements");completeMission(key)}
    else if(action==="compare"){missionScroll("compare")}
    else if(action==="gap"){missionScroll("evidence-board");completeMission(key)}
    else if(action==="publish"){missionScroll("v14research");completeMission(key)}
    else if(action==="stress"){missionScroll("engine");setTimeout(()=>{document.querySelector('[data-mode="manual"]')?.click()},250)}
    else if(action==="receipt"){updateReceipt();missionScroll("missions");completeMission(key,"RECEIPT GENERATED ✓")}
    else if(action==="share"){updateReceipt();missionScroll("missions");setTimeout(()=>document.querySelector("#shareReceipt")?.click(),400);completeMission(key,"SHARED ✓")}
    else {completeMission(key)}
  });
});
missionProgress();

function updateReceipt(){
  const score=Number(document.querySelector('#score')?.textContent||0);
  const state=document.querySelector('#state')?.textContent||'INERT';
  const desc=document.querySelector('#stateDesc')?.textContent||'No observation recorded yet.';
  const stamp=new Date().toLocaleDateString(undefined,{year:'numeric',month:'short',day:'2-digit'}).toUpperCase();
  const rs=document.querySelector('#receiptScore'),rt=document.querySelector('#receiptState'),rx=document.querySelector('#receiptText'),st=document.querySelector('#receiptStamp');
  if(rs)rs.textContent=`${score}/100`; if(rt)rt.textContent=state; if(rx)rx.textContent=desc; if(st)st.textContent=`${stamp} · EXPERIMENT #001`;
}
setInterval(updateReceipt,1200);updateReceipt();
function receiptPayload(){
  updateReceipt();
  const name=document.querySelector('#receiptName')?.textContent||'$COINCHEM';
  const state=document.querySelector('#receiptState')?.textContent||'INERT';
  const score=document.querySelector('#receiptScore')?.textContent||'0/100';
  const observation=document.querySelector('#receiptText')?.textContent||'No observation recorded yet.';
  const stamp=document.querySelector('#receiptStamp')?.textContent||'EXPERIMENT #001';
  return {name,state,score,observation,stamp};
}
function receiptText(){
  const r=receiptPayload();
  return `${r.name} / FIELD RECEIPT\nREACTION STATE: ${r.state}\nMODEL SCORE: ${r.score}\nOBSERVATION: ${r.observation}\n\nCoinChem research artifact — not a price prediction.`;
}
function drawReceiptCard(){
  const c=document.querySelector('#receiptCanvas'); if(!c) return null;
  const ctx=c.getContext('2d'), r=receiptPayload(), w=c.width, h=c.height;
  ctx.fillStyle='#101410'; ctx.fillRect(0,0,w,h);
  ctx.fillStyle='#e8e5db'; ctx.fillRect(70,70,w-140,h-140);
  ctx.fillStyle='#141714';
  ctx.font='700 34px Inter, Arial, sans-serif'; ctx.fillText('COINCHEM',110,145);
  ctx.font='16px monospace'; ctx.fillStyle='#777a73'; ctx.fillText('FIELD RECEIPT / RESEARCH ARTIFACT',110,180);
  ctx.setLineDash([8,8]); ctx.strokeStyle='#aaa89f'; ctx.beginPath(); ctx.moveTo(110,215); ctx.lineTo(w-110,215); ctx.stroke(); ctx.setLineDash([]);
  ctx.fillStyle='#141714'; ctx.font='700 68px Inter, Arial, sans-serif'; ctx.fillText(r.name.slice(0,18),110,325);
  ctx.fillStyle='#777a73'; ctx.font='14px monospace'; ctx.fillText('CURRENT COMPOUND',110,365);
  ctx.fillStyle='#141714'; ctx.font='700 42px Inter, Arial, sans-serif'; ctx.fillText(r.score,110,470);
  ctx.fillStyle='#777a73'; ctx.font='14px monospace'; ctx.fillText('MODEL SCORE',110,505);
  ctx.fillStyle='#141714'; ctx.font='700 42px Inter, Arial, sans-serif'; ctx.fillText(r.state.slice(0,18),540,470);
  ctx.fillStyle='#777a73'; ctx.font='14px monospace'; ctx.fillText('REACTION STATE',540,505);
  ctx.strokeStyle='#c7c4ba'; ctx.beginPath(); ctx.moveTo(110,560); ctx.lineTo(w-110,560); ctx.stroke();
  ctx.fillStyle='#777a73'; ctx.font='14px monospace'; ctx.fillText('OBSERVATION',110,610);
  ctx.fillStyle='#141714'; ctx.font='600 24px monospace';
  const words=r.observation.split(/\s+/); let line='', y=665;
  for(const word of words){ const test=line?line+' '+word:word; if(ctx.measureText(test).width>930){ctx.fillText(line,110,y);line=word;y+=38;if(y>790)break}else line=test; }
  if(line&&y<=790)ctx.fillText(line,110,y);
  ctx.fillStyle='#777a73'; ctx.font='13px monospace'; ctx.fillText(r.stamp,110,860);
  ctx.fillStyle='#8ab58e'; ctx.font='700 25px Inter, Arial, sans-serif'; ctx.fillText('THE MEME IS THE EXPERIMENT.',110,1020);
  ctx.fillStyle='#777a73'; ctx.font='16px monospace'; ctx.fillText('Measure. Observe. Publish.',110,1060);
  ctx.fillStyle='#141714'; ctx.font='13px monospace'; ctx.fillText('coinchemistry / coinchem',110,1260);
  ctx.fillStyle='#8a8c84'; ctx.font='12px monospace'; ctx.fillText('Not financial advice. A research artifact, not a price prediction.',110,1300);
  return c;
}
async function shareReceiptImage(){
  const c=drawReceiptCard(); if(!c) return;
  const blob=await new Promise(resolve=>c.toBlob(resolve,'image/png'));
  if(!blob) return;
  const file=new File([blob],'coinchem-reaction-receipt.png',{type:'image/png'});
  if(navigator.canShare?.({files:[file]})){
    await navigator.share({title:'CoinChem Reaction Receipt',text:receiptText(),files:[file]});
  }else{
    const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='coinchem-reaction-receipt.png';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  }
}
document.querySelector('#copyReceipt')?.addEventListener('click',async()=>{
  const text=receiptText();
  try{await navigator.clipboard.writeText(text);document.querySelector('#copyReceipt').textContent='COPIED ✓';setTimeout(()=>document.querySelector('#copyReceipt').textContent='COPY RECEIPT',1800)}catch{alert(text)}
});
document.querySelector('#saveReceipt')?.addEventListener('click',async()=>{
  const c=drawReceiptCard(); if(!c)return;
  c.toBlob(blob=>{const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='coinchem-reaction-receipt.png';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)},'image/png');
});
document.querySelector('#shareReceipt')?.addEventListener('click',async()=>{
  try{await shareReceiptImage()}catch(e){if(e?.name!=='AbortError') alert('Your browser could not share the image. Use SAVE IMAGE instead.')}});
function updateShareLinks(){
  const text=encodeURIComponent(receiptText());
  const page=encodeURIComponent(location.href.split('#')[0]+'#missions');
  const x=document.querySelector('#shareX'),tg=document.querySelector('#shareTelegram');
  if(x)x.href=`https://twitter.com/intent/tweet?text=${text}&url=${page}`;
  if(tg)tg.href=`https://t.me/share/url?url=${page}&text=${text}`;
}
setInterval(updateShareLinks,1200); updateShareLinks();

/* ============================================================
   V16: CONVERSION + PUBLIC EVIDENCE BOARD
   The top of the site should give a visitor a payoff in seconds,
   while the public board turns published research into a repeatable
   social surface without pretending scores are predictions.
   ============================================================ */
(function(){
  const q=s=>document.querySelector(s);
  const scrollTo=id=>{const el=document.getElementById(id);if(el)el.scrollIntoView({behavior:"smooth",block:"start"})};

  document.querySelectorAll("[data-quick]").forEach(btn=>{
    btn.addEventListener("click",()=>{
      const action=btn.dataset.quick;
      if(action==="research") scrollTo("v14research");
      if(action==="compare") scrollTo("compare");
      if(action==="share") scrollTo("missions");
    });
  });

  q("#heroDemo")?.addEventListener("click",()=>{
    setTimeout(()=>{
      const analyze=q('.mode-tabs .tab[data-mode="manual"]');
      analyze?.click();
      const demo={I:88,N:82,D:74,C:79,L:68,M:91,T:72,R:76,F:12,E:5,H:10};
      Object.entries(demo).forEach(([k,v])=>{
        const input=q(`#sliders input[data-key="${k}"]`);
        if(input){input.value=v;input.dispatchEvent(new Event("input",{bubbles:true}))}
      });
    },450);
  });

  async function loadEvidenceBoard(){
    const grid=q("#evidenceBoard"), status=q("#boardStatus");
    if(!grid)return;
    try{
      const r=await fetch("/api/leaderboard",{headers:{accept:"application/json"}});
      const d=await r.json();
      if(!r.ok)throw new Error(d.error||"Unavailable");
      const rows=Array.isArray(d.reports)?d.reports:[];
      if(!rows.length){
        grid.innerHTML='<div class="board-empty">NO PUBLIC OBSERVATIONS YET · BE THE FIRST TO PUBLISH A RESEARCH REPORT.</div>';
        if(status)status.textContent="PUBLIC RESEARCH LAYER · 0 OBSERVATIONS";
        return;
      }
      grid.innerHTML=rows.slice(0,9).map(r=>{
        const a=r.analysis||{};
        const symbol=escapeHTML(a.symbol||r.symbol||shortMint(r.mint_address)||"TOKEN");
        const id=escapeHTML(r.id||"CC-REPORT");
        const summary=escapeHTML(a.summary||"Published research observation.");
        const dominant=escapeHTML(a.dominantSignal||"—");
        const conf=Number.isFinite(Number(a.confidence))?Number(a.confidence):null;
        const date=r.created_at?new Date(r.created_at).toLocaleDateString(undefined,{month:"short",day:"2-digit"}):"—";
        const href="/reaction.html?id="+encodeURIComponent(r.id||"");
        return `<article class="evidence-card">
          <div class="evidence-card-top"><span>${date} · ${id}</span><b>PUBLIC</b></div>
          <h3>${symbol}</h3>
          <div class="mint">${escapeHTML(shortMint(r.mint_address))}</div>
          <p class="evidence-summary">${summary}</p>
          <div class="evidence-card-meta">
            ${conf==null?"":`<span class="evidence-chip">CONFIDENCE <strong>${conf}/100</strong></span>`}
            <span class="evidence-chip">SIGNAL <strong>${dominant}</strong></span>
          </div>
          <a href="${href}">READ OBSERVATION ↗</a>
        </article>`;
      }).join("");
      if(status)status.textContent=`PUBLIC RESEARCH LAYER · ${rows.length} RECENT OBSERVATION${rows.length===1?"":"S"} · UPDATED LIVE`;
    }catch(e){
      grid.innerHTML='<div class="board-empty">PUBLIC BOARD OFFLINE · THE RESEARCH LAB IS STILL AVAILABLE.</div>';
      if(status)status.textContent="PUBLIC RESEARCH LAYER · OFFLINE";
    }
  }
  loadEvidenceBoard();

  function drawResearchCard(){
    const canvas=q("#v14-share-canvas");
    if(!canvas)return null;
    const ctx=canvas.getContext("2d"),w=canvas.width,h=canvas.height;
    ctx.fillStyle="#101410";ctx.fillRect(0,0,w,h);
    ctx.fillStyle="#ebe8df";ctx.fillRect(55,55,w-110,h-110);
    ctx.fillStyle="#151815";ctx.font="800 34px Inter,Arial,sans-serif";ctx.fillText("COINCHEM",90,125);
    ctx.fillStyle="#70766f";ctx.font="14px monospace";ctx.fillText("VERIFIED RESEARCH OBJECT / PUBLIC OBSERVATION",90,158);
    ctx.strokeStyle="#c2c0b7";ctx.beginPath();ctx.moveTo(90,190);ctx.lineTo(w-90,190);ctx.stroke();
    const token=(q("#v14-token")?.textContent||"TOKEN").slice(0,24);
    const id=q("#v14-report-id")?.textContent||"CC-REPORT";
    const conf=q("#v14-confidence")?.textContent||"—";
    const dominant=q("#v14-dominant")?.textContent||"—";
    const limiting=q("#v14-limiting")?.textContent||"—";
    const summary=(q("#v14-summary")?.textContent||"Research observation pending.").slice(0,240);
    ctx.fillStyle="#151815";ctx.font="700 54px 'Playfair Display',Georgia,serif";ctx.fillText(token,90,290);
    ctx.fillStyle="#777d75";ctx.font="12px monospace";ctx.fillText(id,90,325);
    ctx.font="700 24px Inter,Arial,sans-serif";ctx.fillStyle="#151815";ctx.fillText("CONFIDENCE",90,395);ctx.fillText(conf,90,435);
    ctx.fillText("DOMINANT SIGNAL",410,395);ctx.font="700 20px Inter,Arial,sans-serif";ctx.fillText(dominant.slice(0,24),410,435);
    ctx.font="700 24px Inter,Arial,sans-serif";ctx.fillText("LIMITING SIGNAL",730,395);ctx.font="700 20px Inter,Arial,sans-serif";ctx.fillText(limiting.slice(0,24),730,435);
    ctx.strokeStyle="#c2c0b7";ctx.beginPath();ctx.moveTo(90,485);ctx.lineTo(w-90,485);ctx.stroke();
    ctx.fillStyle="#777d75";ctx.font="12px monospace";ctx.fillText("OBSERVATION",90,525);
    ctx.fillStyle="#151815";ctx.font="17px monospace";
    const words=summary.split(/\s+/);let line="",y=570;
    for(const word of words){const test=line?line+" "+word:word;if(ctx.measureText(test).width>1010){ctx.fillText(line,90,y);line=word;y+=29;if(y>690)break}else line=test}
    if(line&&y<=690)ctx.fillText(line,90,y);
    ctx.fillStyle="#72a97c";ctx.font="800 20px Inter,Arial,sans-serif";ctx.fillText("EVIDENCE FIRST. INTERPRETATION SECOND.",90,790);
    ctx.fillStyle="#777d75";ctx.font="12px monospace";ctx.fillText("coinchem · research instrument · not financial advice",90,830);
    return canvas;
  }

  q("#v14-share-card")?.addEventListener("click",async()=>{
    const canvas=drawResearchCard();if(!canvas)return;
    const blob=await new Promise(resolve=>canvas.toBlob(resolve,"image/png"));
    if(!blob)return;
    const file=new File([blob],"coinchem-research-card.png",{type:"image/png"});
    try{
      if(navigator.canShare?.({files:[file]})){await navigator.share({title:"CoinChem Research Observation",text:"Evidence first. Interpretation second.",files:[file]})}
      else{const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="coinchem-research-card.png";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
    }catch(e){if(e?.name!=="AbortError")alert("Could not share the research card. Use the public report link instead.")}
  });
})();


document.querySelector("#v14-copy-link")?.addEventListener("click",async function(){
  const url=this.dataset.url;
  if(!url)return;
  try{await navigator.clipboard.writeText(url);this.textContent="LINK COPIED";setTimeout(()=>this.textContent="COPY PUBLIC LINK",1800);}
  catch(e){window.prompt("Copy public report link:",url);}
});

document.querySelector("#v14-share-link")?.addEventListener("click",()=>{const copy=document.querySelector("#v14-copy-link");if(copy)copy.dataset.url=document.querySelector("#v14-share-link").href;});
/* ============================================================
   V25: LAUNCH POLISH
   - accessible mobile navigation
   - command palette
   - shareable research URL helper
   - resilient clipboard/toast feedback
   - no external analytics or third-party tracking
   ============================================================ */
(function(){
  const qs=(s,r=document)=>r.querySelector(s);
  const toast=qs("#cc-toast");
  let toastTimer;
  function notify(message){
    if(!toast)return;
    toast.textContent=message;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer=setTimeout(()=>toast.classList.remove("show"),2800);
  }

  const menu=qs(".menu"), mobile=qs(".mobile-nav");
  if(menu && mobile){
    mobile.id="mobile-navigation";
    menu.setAttribute("aria-controls","mobile-navigation");
    const sync=()=>menu.setAttribute("aria-expanded",mobile.classList.contains("open")?"true":"false");
    menu.addEventListener("click",sync);
    mobile.addEventListener("click",e=>{if(e.target.closest("a")){setTimeout(sync,0)}});
    document.addEventListener("keydown",e=>{
      if(e.key==="Escape" && mobile.classList.contains("open")){mobile.classList.remove("open");sync();menu.focus()}
    });
  }

  const modal=qs("#cc-command"), close=qs("#cc-command-close");
  const openPalette=()=>{
    if(!modal)return;
    modal.classList.add("open");modal.setAttribute("aria-hidden","false");document.body.style.overflow="hidden";
    close?.focus();
  };
  const closePalette=()=>{
    if(!modal)return;
    modal.classList.remove("open");modal.setAttribute("aria-hidden","true");document.body.style.overflow="";
  };
  document.addEventListener("keydown",e=>{
    if((e.key==="/"||((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k")) && !/input|textarea|select/i.test(document.activeElement?.tagName||"")){e.preventDefault();openPalette()}
    if(e.key==="Escape" && modal?.classList.contains("open"))closePalette();
  });
  close?.addEventListener("click",closePalette);
  modal?.addEventListener("click",e=>{if(e.target===modal)closePalette()});
  document.querySelectorAll("[data-command-target]").forEach(btn=>btn.addEventListener("click",()=>{
    const el=qs(btn.dataset.commandTarget);
    closePalette();
    setTimeout(()=>el?.scrollIntoView({behavior:"smooth",block:"start"}),30);
  }));

  // Upgrade the hero's "share" path: if there is a current public report,
  // expose its URL without inventing an ID.
  window.CoinChemShare={
    url(id){return id?new URL("/reaction.html?id="+encodeURIComponent(id),location.origin).href:null},
    copy(id){
      const url=this.url(id);
      if(!url){notify("Publish a research observation first.");return Promise.resolve(false)}
      return navigator.clipboard?.writeText(url).then(()=>{notify("PUBLIC REPORT LINK COPIED.");return true}).catch(()=>{notify("Use the report page URL from your browser.");return false});
    }
  };

  // Make external X links safer and keep placeholder links from looking live.
  document.querySelectorAll('a[target="_blank"]').forEach(a=>a.rel=a.rel?`${a.rel} noopener noreferrer`:"noopener noreferrer");

  // Small runtime health indicator: only checks the public board and never
  // sends visitor data anywhere.
  const boardStatus=qs("#evidence-board .board-status, #evidence-board [data-board-status]");
  if(boardStatus) boardStatus.setAttribute("aria-live","polite");
})();
