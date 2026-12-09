"""Self-contained local replay interface; no external scripts or maps."""
PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TransitFlow | Replay Lab</title>
<style>
:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#0b1220;color:#e2e8f0}
body{max-width:920px;margin:auto;padding:24px}h1{font-size:2rem;margin-bottom:4px}
p{line-height:1.6;color:#b8c6d9}.tag{display:inline-block;border:1px solid #b99b54;padding:5px 10px;border-radius:6px;color:#f7cf78}
section{border:1px solid #334155;background:#111c2c;border-radius:12px;padding:20px;margin:18px 0}
label{display:block;font-weight:600;margin:12px 0 6px}textarea{box-sizing:border-box;width:100%;min-height:300px;background:#090e18;border:1px solid #475569;color:#e2e8f0;padding:12px;border-radius:8px;font:13px monospace}
button{padding:11px 16px;border:0;border-radius:8px;background:#7dd3fc;color:#082030;font-weight:700;cursor:pointer}
button:disabled{opacity:.5}pre{white-space:pre-wrap;overflow-wrap:anywhere}.metric{font-size:2rem;font-weight:700;color:#7dd3fc}
a{color:#7dd3fc}footer{color:#94a3b8;font-size:.9rem}
</style></head><body>
<header><span class="tag">REPLAY LAB — NOT LIVE</span><h1>TransitFlow ML</h1><p>Short-horizon GPS displacement exploration. Not bus-stop ETA or a deployed trained model.</p></header>
<section><h2>Service status</h2><p id="health" role="status">Checking local API…</p></section>
<section><h2>Live-origin snapshot audit</h2><p>Captured observations only — not a continuous feed. Feature readiness refers to the acquisition cutoff, not current inference.</p><p id="snapshot-status" role="status">Checking local aggregate report…</p><button id="refresh-snapshot">Refresh snapshot status</button><h3>Local collector heartbeat</h3><p id="collector-status" role="status">Checking collector report…</p><p>Refreshes every 30 seconds while this page is open. A heartbeat is not proof of process liveness.</p></section>
<section><h2>Stop proximity evidence</h2><p>Provider-reported proximity from a bounded SIRI audit, not actual arrival times or stop ETA.</p><p id="proximity-status" role="status">Checking local proximity audit…</p></section>
<section><h2>Historical arrival candidate audit</h2><p>Fixed historical development samples. GPS zone entries are not actual arrivals. Zero candidates are displayed, not omitted.</p><p id="arrival-evidence" role="status">Loading versioned evidence…</p><div id="arrival-days"></div><p><a href="https://github.com/Dinesh0401/TransitFlow-ML/actions/runs/48221312163">Multi-day audit evidence</a></p></section>
<section><h2>Try a prediction</h2><p>The initial example is synthetic. To test real historical observations, supply two normalized observations from the same trip, with mode REPLAY. This interface cannot authenticate their source.</p>
<label for="payload">Observation pair (JSON)</label><textarea id="payload" spellcheck="false"></textarea>
<button id="run">Run baseline prediction</button> <button id="reset">Reset synthetic example</button>
<p id="status" role="status" aria-live="polite"></p></section>
<section><h2>Prediction result</h2><div id="value" class="metric">—</div><p id="description">No prediction requested.</p><pre id="output"></pre></section>
<footer>Local research tool. No continuous live GPS, trained candidate, uncertainty intervals, or public deployment. <a href="/docs">API documentation</a></footer>
<script>
const el=id=>document.getElementById(id);
const previous={source:"synthetic-fixture",vehicle_id:"example-1",route_id:"example-route",trip_id:"example-trip",latitude:40.75,longitude:-73.97,observed_at:"2026-10-07T12:00:00Z",available_at:"2026-10-07T12:00:05Z"};
const current={...previous,latitude:40.751,observed_at:"2026-10-07T12:00:30Z",available_at:"2026-10-07T12:00:35Z"};
function reset(){el("payload").value=JSON.stringify({mode:"SYNTHETIC",asof:current.available_at,previous,current},null,2);el("value").textContent="—";el("output").textContent="";el("description").textContent="No prediction requested.";el("status").textContent="";}
reset();el("reset").onclick=reset;
fetch("/health",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json()}).then(x=>{el("health").textContent=x.mode+" | "+x.model+" | trained model loaded: "+x.trained_model_loaded}).catch(()=>{el("health").textContent="Local API unavailable"});
async function refreshSnapshot(){try{const response=await fetch("/v1/live-status",{cache:"no-store"});if(!response.ok)throw Error("Unavailable");const x=await response.json();el("snapshot-status").textContent=x.status+(x.capture_cutoff_utc?" | Captured: "+x.capture_cutoff_utc+" | Age: "+x.snapshot_age_seconds+" s | Records: "+x.records+" | Ready at capture: "+x.ready_at_capture:"")+" | NOT a continuous feed";}catch(e){el("snapshot-status").textContent="Snapshot status unavailable";}}
async function refreshCollector(){try{const response=await fetch("/v1/collector-status",{cache:"no-store"});if(!response.ok)throw Error("Unavailable");const x=await response.json();el("collector-status").textContent=x.status+(x.heartbeat_age_seconds!==undefined?" | Heartbeat age: "+x.heartbeat_age_seconds+" s | Successful polls: "+x.successes+" | Failures: "+x.failures:"")+(x.snapshot_status?" | "+x.snapshot_status+" | Ready at capture: "+x.ready_at_capture:"");}catch(e){el("collector-status").textContent="Collector status unavailable";}}
async function refreshProximity(){try{const r=await fetch("/v1/proximity-status",{cache:"no-store"});if(!r.ok)throw Error("Unavailable");const x=await r.json();el("proximity-status").textContent=x.status+(x.counts?" | Audited: "+x.audited_at_utc+" | Audit age: "+x.audit_age_seconds+" s | Valid proximity: "+x.counts.fresh_route_stop_proximity+"/"+x.counts.activities+" | Provider at-stop: "+x.counts.provider_at_stop_proximity:"")+" | NOT verified arrivals";}catch(e){el("proximity-status").textContent="Proximity audit unavailable";}}
async function loadArrival(){try{const r=await fetch("/v1/arrival-evidence",{cache:"no-store"});if(!r.ok)throw Error("Unavailable");const x=await r.json();el("arrival-evidence").textContent=x.status+" | "+x.radius_m+" m | NOT verified arrivals";const list=el("arrival-days");list.replaceChildren();for(const day of x.days){const p=document.createElement("p");p.textContent=day.date+" | "+day.candidates+" candidates"+(day.segments!==undefined?" / "+day.segments+" segments":"")+(day.median_seconds!==null?" | median bracket "+day.median_seconds+" s":" | no bracket");list.appendChild(p);}}catch(e){el("arrival-evidence").textContent="Historical evidence unavailable";el("arrival-days").replaceChildren();}}
loadArrival();
function refreshReports(){refreshSnapshot();refreshCollector();refreshProximity();}
el("refresh-snapshot").onclick=refreshReports;refreshReports();setInterval(refreshReports,30000);
el("run").onclick=async()=>{el("run").disabled=true;el("reset").disabled=true;el("status").textContent="Evaluating…";el("value").textContent="—";el("output").textContent="";el("description").textContent="";
try{const body=JSON.parse(el("payload").value);const response=await fetch("/v1/movement",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});const result=await response.json();el("output").textContent=JSON.stringify(result,null,2);if(!response.ok){el("status").textContent="Rejected (HTTP "+response.status+")";return;}el("value").textContent=result.prediction_m.toFixed(2)+" m";el("description").textContent=result.mode+" · displacement baseline · 60–90 second target window";el("status").textContent="Completed";}
catch(e){el("status").textContent="Request failed: "+e.message;}finally{el("run").disabled=false;el("reset").disabled=false;}};
</script></body></html>"""
