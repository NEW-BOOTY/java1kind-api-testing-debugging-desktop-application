# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""
JAVA1KIND™ API Testing & Debugging Desktop Application
Product ID: J1K-ATD-008
Flask Web UI — Full-featured API testing interface
"""

import json
import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from dataclasses import asdict

from flask import Flask, jsonify, render_template_string, request
from flask_wtf.csrf import CSRFProtect, generate_csrf

from core.api_tester import (
    APIRequest,
    AuthConfig,
    AssertionEngine,
    Collection,
    CollectionRunner,
    CurlConverter,
    Environment,
    HTTPClient,
    OpenAPIImporter,
    RequestHeader,
    RequestParam,
    TestAssertion,
    Workspace,
)

app = Flask(__name__)
app.secret_key = (os.environ.get("SECRET_KEY") or os.environ.get("J1K_SECRET_KEY")
                  or os.urandom(32).hex())
app.config["WTF_CSRF_TIME_LIMIT"] = None
# No login (trusted local tool), but CSRF tokens stop other websites from
# driving this localhost app (e.g. POSTing /api/request) via your browser.
csrf = CSRFProtect(app)

WORKSPACE_PATH = os.environ.get("J1K_WORKSPACE") or (
    str(Path(os.environ["DATA_DIR"]) / "workspace") if os.environ.get("DATA_DIR")
    else str(Path.home() / ".j1k-api-tester"))
workspace = Workspace(WORKSPACE_PATH)
client = HTTPClient()
assertion_engine = AssertionEngine()
curl_converter = CurlConverter()
openapi_importer = OpenAPIImporter()

HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>JAVA1KIND™ API Tester</title>
<style>
:root{--primary:#2d5f9a;--bg:#0d1117;--surface:#161b22;--surface2:#21262d;--border:#30363d;--text:#e6edf3;--muted:#8b949e;--green:#22c55e;--red:#ef4444;--yellow:#f59e0b;--blue:#3b82f6}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,"Segoe UI",system-ui,sans-serif;background:var(--bg);color:var(--text);font-size:14px;height:100vh;overflow:hidden;display:flex;flex-direction:column}
.topbar{background:var(--surface);border-bottom:1px solid var(--border);padding:.5rem 1rem;display:flex;align-items:center;gap:1rem;flex-shrink:0}
.brand{font-size:14px;font-weight:700;color:var(--primary)}
.brand small{font-weight:400;color:var(--muted);font-size:11px}
.main{display:flex;flex:1;overflow:hidden}
.sidebar{width:260px;background:var(--surface);border-right:1px solid var(--border);display:flex;flex-direction:column;overflow:hidden}
.sidebar-tabs{display:flex;border-bottom:1px solid var(--border)}
.sidebar-tabs button{flex:1;padding:.5rem;background:none;border:none;color:var(--muted);font-size:12px;cursor:pointer;border-bottom:2px solid transparent}
.sidebar-tabs button.active{color:var(--text);border-bottom-color:var(--primary)}
.sidebar-content{flex:1;overflow-y:auto;padding:.5rem}
.collection-item{padding:.4rem .5rem;border-radius:4px;cursor:pointer;font-size:12px;color:var(--muted);display:flex;align-items:center;gap:.4rem}
.collection-item:hover{background:var(--surface2);color:var(--text)}
.section-label{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);padding:.5rem;margin-top:.5rem}
.editor{flex:1;display:flex;flex-direction:column;overflow:hidden}
.request-bar{display:flex;gap:.5rem;padding:.75rem 1rem;border-bottom:1px solid var(--border);align-items:center}
.method-select{background:var(--surface2);border:1px solid var(--border);color:var(--text);padding:.4rem .5rem;border-radius:4px;font-size:13px;font-weight:600}
.url-input{flex:1;background:var(--surface2);border:1px solid var(--border);color:var(--text);padding:.4rem .75rem;border-radius:4px;font-size:13px}
.url-input:focus{outline:none;border-color:var(--primary)}
.send-btn{background:var(--primary);color:#fff;border:none;padding:.4rem 1.25rem;border-radius:4px;font-size:13px;font-weight:500;cursor:pointer}
.send-btn:hover{background:#1a3d6b}
.req-tabs{display:flex;gap:.5rem;padding:.5rem 1rem;border-bottom:1px solid var(--border)}
.req-tabs button{background:none;border:none;color:var(--muted);font-size:12px;padding:.25rem .5rem;cursor:pointer;border-bottom:2px solid transparent;border-radius:2px}
.req-tabs button.active{color:var(--text);border-bottom-color:var(--primary)}
.tab-panel{display:none;flex:1;overflow:auto;padding:1rem}
.tab-panel.active{display:flex;flex-direction:column}
textarea.code{flex:1;background:var(--surface2);border:1px solid var(--border);color:var(--text);font-family:monospace;font-size:12px;padding:.75rem;border-radius:4px;resize:none;min-height:120px}
.kv-row{display:flex;gap:.5rem;margin-bottom:.35rem;align-items:center}
.kv-row input{flex:1;background:var(--surface2);border:1px solid var(--border);color:var(--text);padding:.3rem .5rem;border-radius:4px;font-size:12px}
.kv-row input:focus{outline:none;border-color:var(--primary)}
.kv-row button{background:none;border:none;color:var(--muted);cursor:pointer;font-size:14px}
.add-btn{background:none;border:1px dashed var(--border);color:var(--muted);padding:.3rem 1rem;border-radius:4px;cursor:pointer;font-size:11px;width:100%;margin-top:.5rem}
.add-btn:hover{border-color:var(--primary);color:var(--primary)}
.response-pane{height:45%;border-top:1px solid var(--border);display:flex;flex-direction:column;overflow:hidden}
.response-status{display:flex;align-items:center;gap:1rem;padding:.5rem 1rem;border-bottom:1px solid var(--border);font-size:12px;background:var(--surface)}
.status-pill{padding:2px 10px;border-radius:999px;font-weight:700;font-size:12px}
.s2xx{background:#166534;color:#fff} .s3xx{background:#1e40af;color:#fff} .s4xx{background:#92400e;color:#fff} .s5xx{background:#991b1b;color:#fff} .s0{background:#374151;color:#fff}
.response-body{flex:1;overflow:auto;padding:1rem;font-family:monospace;font-size:12px;white-space:pre-wrap;line-height:1.5;background:var(--bg)}
.assertions-list .assert-row{display:flex;gap:.5rem;margin-bottom:.4rem;align-items:center}
.assert-row select,.assert-row input{background:var(--surface2);border:1px solid var(--border);color:var(--text);padding:.3rem .5rem;border-radius:4px;font-size:12px}
.assert-result{padding:.25rem .5rem;border-radius:4px;font-size:11px;font-family:monospace;margin:.2rem 0}
.assert-pass{background:#14532d;color:#bbf7d0} .assert-fail{background:#450a0a;color:#fca5a5}
.empty-state{text-align:center;padding:3rem;color:var(--muted)}
.history-item{padding:.4rem .5rem;border-radius:4px;font-size:11px;cursor:pointer;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--border)}
.history-item:hover{background:var(--surface2)}
.method-badge{font-size:10px;font-weight:700;padding:1px 5px;border-radius:2px;color:#fff}
.GET{background:#166534}.POST{background:#1e40af}.PUT{background:#92400e}.DELETE{background:#991b1b}.PATCH{background:#5b21b6}
select.auth-type{width:100%;background:var(--surface2);border:1px solid var(--border);color:var(--text);padding:.4rem;border-radius:4px;font-size:12px;margin-bottom:.5rem}
</style>
</head>
<body>
<div class="topbar">
  <span class="brand">JAVA1KIND™ API Tester <small>J1K-ATD-008 v1.0.0</small></span>
  <button onclick="newRequest()" style="background:var(--surface2);border:1px solid var(--border);color:var(--text);padding:.3rem .75rem;border-radius:4px;font-size:12px;cursor:pointer">+ New Request</button>
  <button onclick="showImportCurl()" style="background:none;border:1px solid var(--border);color:var(--muted);padding:.3rem .75rem;border-radius:4px;font-size:12px;cursor:pointer">Import cURL</button>
  <button onclick="showImportOpenApi()" style="background:none;border:1px solid var(--border);color:var(--muted);padding:.3rem .75rem;border-radius:4px;font-size:12px;cursor:pointer">Import OpenAPI</button>
  <button onclick="showSaveCollection()" style="background:none;border:1px solid var(--border);color:var(--muted);padding:.3rem .75rem;border-radius:4px;font-size:12px;cursor:pointer">Save to Collection</button>
</div>
<div class="main">
  <!-- Sidebar -->
  <div class="sidebar">
    <div class="sidebar-tabs">
      <button class="active" onclick="showSidebarTab('collections',this)">Collections</button>
      <button onclick="showSidebarTab('history',this)">History</button>
      <button onclick="showSidebarTab('envs',this)">Env</button>
    </div>
    <div class="sidebar-content">
      <div id="tab-collections">
        <p class="section-label">Collections</p>
        <div id="collectionList"><p style="color:var(--muted);font-size:11px;padding:.5rem">No collections yet.</p></div>
      </div>
      <div id="tab-history" style="display:none">
        <p class="section-label">Recent Requests</p>
        <div id="historyList"></div>
      </div>
      <div id="tab-envs" style="display:none">
        <p class="section-label">Environments</p>
        <div id="envList"><p style="color:var(--muted);font-size:11px;padding:.5rem">No environments.</p></div>
        <button class="add-btn" onclick="showCreateEnv()">+ New Environment</button>
      </div>
    </div>
  </div>

  <!-- Request Editor -->
  <div class="editor">
    <div class="request-bar">
      <select class="method-select" id="reqMethod">
        <option>GET</option><option>POST</option><option>PUT</option>
        <option>DELETE</option><option>PATCH</option><option>OPTIONS</option><option>HEAD</option>
      </select>
      <input class="url-input" id="reqUrl" placeholder="https://api.example.com/endpoint" type="url">
      <button class="send-btn" onclick="sendRequest()">Send</button>
    </div>
    <div class="req-tabs">
      <button class="active" onclick="showReqTab('params',this)">Params</button>
      <button onclick="showReqTab('headers',this)">Headers</button>
      <button onclick="showReqTab('body',this)">Body</button>
      <button onclick="showReqTab('auth',this)">Auth</button>
      <button onclick="showReqTab('assertions',this)">Tests</button>
    </div>
    <div id="tab-params" class="tab-panel active">
      <div id="paramRows"></div>
      <button class="add-btn" onclick="addKvRow('paramRows','param')">+ Add Parameter</button>
    </div>
    <div id="tab-headers" class="tab-panel">
      <div id="headerRows"></div>
      <button class="add-btn" onclick="addKvRow('headerRows','header')">+ Add Header</button>
    </div>
    <div id="tab-body" class="tab-panel">
      <select id="bodyType" style="background:var(--surface2);border:1px solid var(--border);color:var(--text);padding:.35rem;border-radius:4px;font-size:12px;margin-bottom:.5rem" onchange="toggleBody()">
        <option value="none">None</option><option value="json">JSON</option>
        <option value="form">Form URL-Encoded</option><option value="text">Plain Text</option>
      </select>
      <textarea class="code" id="bodyContent" placeholder='{"key": "value"}' style="display:none"></textarea>
    </div>
    <div id="tab-auth" class="tab-panel">
      <select class="auth-type" id="authType" onchange="toggleAuth()">
        <option value="none">No Auth</option>
        <option value="api_key">API Key</option>
        <option value="bearer">Bearer Token</option>
        <option value="basic">Basic Auth</option>
      </select>
      <div id="authFields"></div>
    </div>
    <div id="tab-assertions" class="tab-panel">
      <div id="assertionRows"></div>
      <button class="add-btn" onclick="addAssertionRow()">+ Add Assertion</button>
    </div>
    <!-- Response -->
    <div class="response-pane">
      <div class="response-status" id="responseStatus">
        <span style="color:var(--muted);font-size:12px">Response will appear here after sending a request.</span>
      </div>
      <div class="req-tabs" style="border-top:none">
        <button class="active" onclick="showRespTab('body',this)">Body</button>
        <button onclick="showRespTab('headers',this)">Headers</button>
        <button onclick="showRespTab('results',this)">Test Results</button>
      </div>
      <div id="resp-body" class="response-body" style="display:block"></div>
      <div id="resp-headers" class="response-body" style="display:none"></div>
      <div id="resp-results" class="response-body" style="display:none"></div>
    </div>
  </div>
</div>
<script>
const CSRF_TOKEN = "__CSRF_TOKEN__";
let activeEnvId = null;
function esc(s) { const d = document.createElement('div'); d.textContent = s == null ? '' : String(s); return d.innerHTML; }
function apiFetch(url, opts) {
  opts = opts || {}; opts.headers = Object.assign({'Content-Type':'application/json','X-CSRFToken':CSRF_TOKEN}, opts.headers || {});
  return fetch(url, opts);
}
function showSidebarTab(name, btn) {
  document.querySelectorAll('.sidebar-tabs button').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  ['collections','history','envs'].forEach(t=>{
    document.getElementById('tab-'+t).style.display = t===name?'block':'none';
  });
  if(name==='history') loadHistory();
}
function showReqTab(name, btn) {
  document.querySelectorAll('.req-tabs:not(.sidebar-tabs) button').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  ['params','headers','body','auth','assertions'].forEach(t=>{
    const el = document.getElementById('tab-'+t);
    if(el) el.classList.toggle('active', t===name);
  });
}
function showRespTab(name, btn) {
  document.querySelectorAll('.req-tabs button').forEach(b=>b.classList.remove('active'));
  ['body','headers','results'].forEach(t=>{
    const el = document.getElementById('resp-'+t);
    if(el) el.style.display = t===name?'block':'none';
  });
}
function addKvRow(containerId, type) {
  const container = document.getElementById(containerId);
  const row = document.createElement('div');
  row.className = 'kv-row';
  row.innerHTML = `<input placeholder="Key" class="${type}-key"><input placeholder="Value" class="${type}-val"><button onclick="this.parentElement.remove()">×</button>`;
  container.appendChild(row);
}
function toggleBody() {
  const type = document.getElementById('bodyType').value;
  document.getElementById('bodyContent').style.display = type==='none'?'none':'flex';
}
function toggleAuth() {
  const type = document.getElementById('authType').value;
  const fields = document.getElementById('authFields');
  if(type==='api_key') fields.innerHTML = `<input id="apiKey" class="url-input" placeholder="API Key value" style="margin-bottom:.5rem"><input id="apiKeyHeader" class="url-input" placeholder="Header name (default: X-API-Key)">`;
  else if(type==='bearer') fields.innerHTML = `<input id="bearerToken" class="url-input" placeholder="Bearer token">`;
  else if(type==='basic') fields.innerHTML = `<input id="basicUser" class="url-input" placeholder="Username" style="margin-bottom:.5rem"><input id="basicPass" class="url-input" placeholder="Password" type="password">`;
  else fields.innerHTML = '';
}
function addAssertionRow() {
  const container = document.getElementById('assertionRows');
  const row = document.createElement('div');
  row.className = 'assert-row';
  row.innerHTML = `<select><option value="status_code">Status Code</option><option value="json_path">JSON Path</option><option value="response_time">Response Time (ms)</option><option value="body_contains">Body Contains</option><option value="header">Header</option></select><input placeholder="Target (e.g. $.data.id)" style="flex:1"><select><option value="eq">==</option><option value="ne">!=</option><option value="gt">&gt;</option><option value="lt">&lt;</option><option value="contains">contains</option><option value="exists">exists</option></select><input placeholder="Expected value" style="flex:.7"><button onclick="this.parentElement.remove()">×</button>`;
  container.appendChild(row);
}
function getKvRows(cls1, cls2) {
  const rows = [];
  document.querySelectorAll('.kv-row').forEach(row=>{
    const k = row.querySelector('.'+cls1)?.value;
    const v = row.querySelector('.'+cls2)?.value;
    if(k) rows.push({key:k, value:v||'', enabled:true});
  });
  return rows;
}
function collectRequest() {
  const authType = document.getElementById('authType').value;
  const auth = {type:authType};
  if(authType==='api_key') { auth.api_key=document.getElementById('apiKey')?.value||''; auth.api_key_header=document.getElementById('apiKeyHeader')?.value||'X-API-Key'; }
  if(authType==='bearer') auth.bearer_token=document.getElementById('bearerToken')?.value||'';
  if(authType==='basic') { auth.basic_username=document.getElementById('basicUser')?.value||''; auth.basic_password=document.getElementById('basicPass')?.value||''; }
  const assertions = [];
  document.querySelectorAll('.assert-row').forEach(row=>{
    const selects = row.querySelectorAll('select'); const inputs = row.querySelectorAll('input');
    if(inputs[0]?.value || inputs[1]?.value || ['status_code','response_time'].includes(selects[0].value))
      assertions.push({type:selects[0].value, target:inputs[0]?.value||'', operator:selects[1].value, expected:inputs[1]?.value});
  });
  return {method: document.getElementById('reqMethod').value,
    url: document.getElementById('reqUrl').value.trim(),
    headers: getKvRows('header-key','header-val'),
    params: getKvRows('param-key','param-val'),
    body: document.getElementById('bodyContent').value,
    body_type: document.getElementById('bodyType').value, auth, assertions};
}
function fillRequest(r) {
  document.getElementById('reqMethod').value = r.method || 'GET';
  document.getElementById('reqUrl').value = r.url || '';
  document.getElementById('paramRows').innerHTML=''; document.getElementById('headerRows').innerHTML='';
  (r.params||[]).forEach(p=>{ addKvRow('paramRows','param'); const rows=document.querySelectorAll('#paramRows .kv-row'); const row=rows[rows.length-1]; row.querySelector('.param-key').value=p.key||''; row.querySelector('.param-val').value=p.value||''; });
  (r.headers||[]).forEach(h=>{ addKvRow('headerRows','header'); const rows=document.querySelectorAll('#headerRows .kv-row'); const row=rows[rows.length-1]; row.querySelector('.header-key').value=h.key||''; row.querySelector('.header-val').value=h.value||''; });
  document.getElementById('bodyType').value = r.body_type || 'none'; toggleBody();
  document.getElementById('bodyContent').value = r.body || '';
  const auth = r.auth || {type:'none'};
  document.getElementById('authType').value = auth.type || 'none'; toggleAuth();
  if(auth.type==='api_key'){ document.getElementById('apiKey').value=auth.api_key||''; document.getElementById('apiKeyHeader').value=auth.api_key_header||'X-API-Key'; }
  if(auth.type==='bearer') document.getElementById('bearerToken').value=auth.bearer_token||'';
  if(auth.type==='basic'){ document.getElementById('basicUser').value=auth.basic_username||''; document.getElementById('basicPass').value=auth.basic_password||''; }
  document.getElementById('assertionRows').innerHTML='';
  (r.assertions||[]).forEach(a=>{ addAssertionRow(); const rows=document.querySelectorAll('.assert-row'); const row=rows[rows.length-1]; const s=row.querySelectorAll('select'); const i=row.querySelectorAll('input'); s[0].value=a.type; i[0].value=a.target||''; s[1].value=a.operator||'eq'; i[1].value=a.expected==null?'':a.expected; });
}
async function sendRequest() {
  const method = document.getElementById('reqMethod').value;
  const url = document.getElementById('reqUrl').value.trim();
  if(!url) { alert('Please enter a URL.'); return; }
  const authType = document.getElementById('authType').value;
  const auth = {type:authType};
  if(authType==='api_key') { auth.api_key=document.getElementById('apiKey')?.value||''; auth.api_key_header=document.getElementById('apiKeyHeader')?.value||'X-API-Key'; }
  if(authType==='bearer') auth.bearer_token=document.getElementById('bearerToken')?.value||'';
  if(authType==='basic') { auth.basic_username=document.getElementById('basicUser')?.value||''; auth.basic_password=document.getElementById('basicPass')?.value||''; }
  const assertions = [];
  document.querySelectorAll('.assert-row').forEach(row=>{
    const selects = row.querySelectorAll('select');
    const inputs = row.querySelectorAll('input');
    if(inputs[0]?.value || inputs[1]?.value || ['status_code','response_time'].includes(selects[0].value)) assertions.push({type:selects[0].value, target:inputs[0]?.value||'', operator:selects[1].value, expected:inputs[1]?.value});
  });
  const payload = Object.assign(collectRequest(), {environment_id: activeEnvId});
  document.getElementById('responseStatus').innerHTML = '<span style="color:var(--muted)">Sending...</span>';
  try {
    const r = await apiFetch('/api/request', {method:'POST',body:JSON.stringify(payload)});
    const data = await r.json();
    if(data.error) { document.getElementById('responseStatus').innerHTML=`<span style="color:var(--red)">${esc(data.error)}</span>`; return; }
    const resp = data.response;
    const cls = resp.status_code>=500?'s5xx':resp.status_code>=400?'s4xx':resp.status_code>=300?'s3xx':resp.status_code>=200?'s2xx':'s0';
    document.getElementById('responseStatus').innerHTML = `<span class="status-pill ${cls}">${resp.status_code} ${esc(resp.status_text)}</span><span>${resp.elapsed_ms}ms</span><span>${resp.body_bytes} bytes</span>`;
    document.getElementById('resp-body').textContent = tryPrettyJson(resp.body);
    const hdr = Object.entries(resp.headers||{}).map(([k,v])=>`${k}: ${v}`).join('\n');
    document.getElementById('resp-headers').textContent = hdr;
    if(data.assertion_results?.length) {
      document.getElementById('resp-results').innerHTML = data.assertion_results.map(a=>`<div class="assert-result ${a.passed?'assert-pass':'assert-fail'}">${esc(a.message)}</div>`).join('');
    } else {
      document.getElementById('resp-results').textContent = 'No assertions configured.';
    }
    loadHistory();
  } catch(e) {
    document.getElementById('responseStatus').innerHTML = `<span style="color:var(--red)">Error: ${esc(e.message)}</span>`;
  }
}
function tryPrettyJson(str) {
  try { return JSON.stringify(JSON.parse(str), null, 2); } catch { return str; }
}
async function loadHistory() {
  const r = await fetch('/api/history');
  const data = await r.json();
  const el = document.getElementById('historyList');
  if(!data.history?.length) { el.innerHTML='<p style="color:var(--muted);font-size:11px;padding:.5rem">No history.</p>'; return; }
  el.innerHTML = data.history.map(h=>`
    <div class="history-item">
      <div style="display:flex;gap:.4rem;align-items:center;overflow:hidden">
        <span class="method-badge ${esc(h.method)}">${esc(h.method)}</span>
        <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:11px">${esc(h.url)}</span>
      </div>
      <span style="color:var(--muted);font-size:10px">${esc(h.status_code||'ERR')}</span>
    </div>`).join('');
}
async function loadCollections() {
  const r = await fetch('/api/collections');
  const data = await r.json();
  const el = document.getElementById('collectionList');
  if(!data.collections?.length) { el.innerHTML='<p style="color:var(--muted);font-size:11px;padding:.5rem">No collections.</p>'; return; }
  el.innerHTML = '';
  data.collections.forEach(c=>{
    const div = document.createElement('div'); div.className='collection-item';
    const label = document.createElement('span'); label.textContent = '📁 ' + c.name + ' (' + c.request_count + ')';
    label.style.flex='1'; label.onclick = ()=>loadCollection(c.id);
    const run = document.createElement('button'); run.textContent='▶ Run'; run.title='Run all requests in this collection';
    run.onclick = (ev)=>{ ev.stopPropagation(); runCollection(c.id, c.name); };
    div.appendChild(label); div.appendChild(run); el.appendChild(div);
  });
}
function newRequest() {
  document.getElementById('reqUrl').value='';
  document.getElementById('reqMethod').value='GET';
  document.getElementById('bodyContent').value='';
  document.getElementById('paramRows').innerHTML='';
  document.getElementById('headerRows').innerHTML='';
  document.getElementById('assertionRows').innerHTML='';
  document.getElementById('responseStatus').innerHTML='<span style="color:var(--muted);font-size:12px">Response will appear here after sending a request.</span>';
  document.getElementById('resp-body').textContent='';
}
function showImportCurl() {
  const curl = prompt('Paste a cURL command:');
  if(!curl) return;
  apiFetch('/api/import-curl',{method:'POST',body:JSON.stringify({curl})})
    .then(r=>r.json()).then(data=>{
      if(data.error){alert(data.error);return;}
      fillRequest(data.request || data);
    });
}
async function showSaveCollection() {
  const name = prompt('Collection name:');
  if(!name) return;
  const colName = prompt('Request name:', document.getElementById('reqUrl').value);
  const payload = {collection_name: name,
    request: Object.assign(collectRequest(), {name: colName||'Request'})};
  const r = await apiFetch('/api/collections/save',{method:'POST',body:JSON.stringify(payload)});
  const data = await r.json();
  if(data.ok) { loadCollections(); alert('Saved to collection!'); }
}
function showCreateEnv() {
  const name = prompt('Environment name:');
  if(!name) return;
  apiFetch('/api/environments',{method:'POST',body:JSON.stringify({name})})
    .then(r=>r.json()).then(()=>loadEnvs());
}
async function loadEnvs() {
  const r = await fetch('/api/environments');
  const data = await r.json();
  const el = document.getElementById('envList');
  if(!data.environments?.length) { el.innerHTML='<p style="color:var(--muted);font-size:11px;padding:.5rem">No environments.</p>'; return; }
  el.innerHTML = '';
  data.environments.forEach(e=>{
    const div = document.createElement('div'); div.className='collection-item';
    if(e.id===activeEnvId) div.style.background='var(--surface2)';
    const label = document.createElement('span'); label.textContent='🌍 '+e.name+(e.id===activeEnvId?' (active)':'');
    label.style.flex='1'; label.title='Click to select; {{variables}} are substituted on send/run';
    label.onclick=()=>{ activeEnvId = (activeEnvId===e.id? null : e.id); loadEnvs(); };
    const edit = document.createElement('button'); edit.textContent='Variables';
    edit.onclick=async (ev)=>{ ev.stopPropagation();
      const raw = prompt('Variables as JSON object, e.g. {"base_url":"https://api.example.com"}', JSON.stringify(e.variables||{}));
      if(raw===null) return;
      let vars; try { vars = JSON.parse(raw); } catch(err) { alert('Invalid JSON: '+err.message); return; }
      const r = await apiFetch('/api/environments/'+encodeURIComponent(e.id), {method:'POST', body:JSON.stringify({variables:vars})});
      const d = await r.json(); if(d.ok) loadEnvs(); else alert(d.error||'Save failed');
    };
    div.appendChild(label); div.appendChild(edit); el.appendChild(div);
  });
}
async function loadCollection(id) {
  const r = await fetch('/api/collections/' + encodeURIComponent(id));
  const data = await r.json();
  if(data.error) { alert(data.error); return; }
  const reqs = data.collection.requests || [];
  if(!reqs.length) { alert('Collection has no requests.'); return; }
  let idx = 0;
  if(reqs.length > 1) {
    const listing = reqs.map((q,i)=>i+': '+(q.name||q.method+' '+q.url)).join('\n');
    const pick = prompt('Choose a request number:\n'+listing, '0');
    if(pick===null) return;
    idx = parseInt(pick, 10);
    if(isNaN(idx) || idx<0 || idx>=reqs.length) { alert('Invalid choice.'); return; }
  }
  fillRequest(reqs[idx]);
}
async function runCollection(id, name) {
  if(!confirm('Run all requests in "'+name+'"? This sends real HTTP requests.')) return;
  const r = await apiFetch('/api/collections/'+encodeURIComponent(id)+'/run',
    {method:'POST', body:JSON.stringify({environment_id: activeEnvId})});
  const d = await r.json();
  if(d.error) { alert(d.error); return; }
  const lines = (d.results||[]).map(x=>(x.all_assertions_passed?'✓':'✗')+' '+x.name+' — '+(x.status_code||'ERR'));
  alert('Collection run: '+d.passed+'/'+d.total+' passed ('+d.success_rate+'%)\n'+lines.join('\n'));
  loadHistory();
}
function showImportOpenApi() {
  const raw = prompt('Paste an OpenAPI 3.x JSON document:');
  if(!raw) return;
  let spec; try { spec = JSON.parse(raw); } catch(e) { alert('Invalid JSON: '+e.message); return; }
  const base = prompt('Base URL override (blank = use spec servers):', '') || '';
  apiFetch('/api/import-openapi', {method:'POST', body:JSON.stringify({spec, base_url: base})})
    .then(r=>r.json()).then(d=>{
      if(d.error) { alert(d.error); return; }
      alert('Imported collection "'+d.name+'" with '+d.request_count+' request(s).');
      loadCollections();
    });
}
loadCollections();
loadHistory();
loadEnvs();
</script>
</body>
</html>'''


@app.route("/")
def index():
    return HTML.replace("__CSRF_TOKEN__", generate_csrf())


def _request_from_payload(data, req_id=None):
    auth_data = data.get("auth") or {}
    auth = AuthConfig(
        type=auth_data.get("type", "none"),
        api_key=auth_data.get("api_key", ""),
        api_key_header=auth_data.get("api_key_header", "X-API-Key"),
        bearer_token=auth_data.get("bearer_token", ""),
        basic_username=auth_data.get("basic_username", ""),
        basic_password=auth_data.get("basic_password", ""),
    )
    return APIRequest(
        id=req_id or str(uuid.uuid4()),
        name=data.get("name", ""),
        method=(data.get("method") or "GET").upper(),
        url=data.get("url", ""),
        headers=[RequestHeader(h["key"], h.get("value", ""))
                 for h in data.get("headers", []) if h.get("key")],
        params=[RequestParam(p["key"], p.get("value", ""))
                for p in data.get("params", []) if p.get("key")],
        body=data.get("body", ""),
        body_type=data.get("body_type", "none"),
        auth=auth,
        assertions=[TestAssertion(type=a["type"], target=a.get("target", ""),
                                  operator=a.get("operator", "eq"),
                                  expected=a.get("expected"))
                    for a in data.get("assertions", []) if a.get("type")],
    )


@app.route("/api/request", methods=["POST"])
def api_request():
    data = request.get_json(force=True) or {}
    api_req = _request_from_payload(data)
    if not api_req.url:
        return jsonify({"error": "URL is required"}), 400
    variables = {}
    env_id = data.get("environment_id")
    if env_id:
        env = workspace.get_environment(env_id)
        if env:
            variables.update(env.variables)
            variables.update(env.secrets)
    response = client.execute(api_req, variables)
    workspace.add_to_history(api_req, response)
    assertions = api_req.assertions
    assertion_results = assertion_engine.run(response, assertions) if assertions else []
    return jsonify({
        "response": {
            "status_code": response.status_code,
            "status_text": response.status_text,
            "headers": response.headers,
            "body": response.body[:100000],
            "body_bytes": response.body_bytes,
            "elapsed_ms": response.elapsed_ms,
            "error": response.error,
        },
        "assertion_results": [
            {"passed": r.passed, "message": r.message} for r in assertion_results
        ],
    })


@app.route("/api/history")
def api_history():
    return jsonify({"history": workspace.get_history(50)})


@app.route("/api/collections")
def api_collections():
    return jsonify({"collections": workspace.list_collections()})


@app.route("/api/collections/save", methods=["POST"])
def api_save_collection():
    data = request.get_json(force=True)
    col_name = data.get("collection_name", "My Collection")
    req_data = data.get("request", {})

    # Find or create collection
    existing = next((c for c in workspace.list_collections() if c["name"] == col_name), None)
    if existing:
        col = workspace.get_collection(existing["id"])
    else:
        col = Collection(id=str(uuid.uuid4()), name=col_name)

    if col is None:
        return jsonify({"error": "Collection not found"}), 404
    col.requests.append(_request_from_payload(req_data))
    workspace.save_collection(col)
    return jsonify({"ok": True, "collection_id": col.id})


@app.route("/api/collections/<collection_id>")
def api_get_collection(collection_id):
    col = workspace.get_collection(collection_id)
    if not col:
        return jsonify({"error": "Collection not found"}), 404
    return jsonify({"collection": asdict(col)})


@app.route("/api/collections/<collection_id>/run", methods=["POST"])
def api_run_collection(collection_id):
    col = workspace.get_collection(collection_id)
    if not col:
        return jsonify({"error": "Collection not found"}), 404
    data = request.get_json(silent=True) or {}
    env = workspace.get_environment(data["environment_id"]) if data.get("environment_id") else None
    runner = CollectionRunner(client, assertion_engine)
    result = runner.run(col, environment=env)
    for rr in result.request_results:
        workspace.add_to_history(rr.request, rr.response)
    return jsonify({
        "ok": True, "collection": result.collection_name,
        "total": result.total_requests, "passed": result.passed,
        "failed": result.failed, "success_rate": result.success_rate,
        "total_elapsed_ms": result.total_elapsed_ms,
        "results": [{"name": rr.request.name, "method": rr.request.method,
                     "url": rr.request.url,
                     "status_code": rr.response.status_code if rr.response else 0,
                     "all_assertions_passed": rr.all_assertions_passed,
                     "assertions": [{"passed": a.passed, "message": a.message}
                                    for a in rr.assertions]}
                    for rr in result.request_results],
    })


@app.route("/api/import-openapi", methods=["POST"])
def api_import_openapi():
    data = request.get_json(force=True) or {}
    spec = data.get("spec")
    if isinstance(spec, str):
        try:
            spec = json.loads(spec)
        except ValueError:
            return jsonify({"error": "spec is not valid JSON"}), 400
    if not isinstance(spec, dict) or "paths" not in spec:
        return jsonify({"error": "spec must be an OpenAPI document with paths"}), 400
    col = openapi_importer.import_spec(spec, base_url=data.get("base_url", ""))
    workspace.save_collection(col)
    return jsonify({"ok": True, "collection_id": col.id, "name": col.name,
                    "request_count": len(col.requests)})


@app.route("/api/import-curl", methods=["POST"])
def api_import_curl():
    data = request.get_json(force=True)
    curl_cmd = data.get("curl", "")
    req = curl_converter.import_curl(curl_cmd)
    if not req:
        return jsonify({"error": "Could not parse cURL command"}), 400
    return jsonify({"method": req.method, "url": req.url, "request": asdict(req)})


@app.route("/api/environments", methods=["GET", "POST"])
def api_environments():
    if request.method == "POST":
        data = request.get_json(force=True) or {}
        variables = data.get("variables") or {}
        if not isinstance(variables, dict):
            return jsonify({"error": "variables must be a JSON object"}), 400
        env = Environment(id=str(uuid.uuid4()),
                          name=data.get("name", "New Environment"),
                          variables={str(k): str(v) for k, v in variables.items()})
        workspace.save_environment(env)
        return jsonify({"ok": True, "id": env.id})
    return jsonify({"environments": workspace.list_environments()})


@app.route("/api/environments/<env_id>", methods=["POST"])
def api_update_environment(env_id):
    env = workspace.get_environment(env_id)
    if not env:
        return jsonify({"error": "Environment not found"}), 404
    data = request.get_json(force=True) or {}
    if "name" in data:
        env.name = str(data["name"])
    if "variables" in data:
        if not isinstance(data["variables"], dict):
            return jsonify({"error": "variables must be a JSON object"}), 400
        env.variables = {str(k): str(v) for k, v in data["variables"].items()}
    workspace.save_environment(env)
    return jsonify({"ok": True, "id": env.id})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5008))
    host = os.environ.get("HOST", "127.0.0.1")
    print("JAVA1KIND™ API Testing & Debugging Desktop Application — J1K-ATD-008 v1.0.0")
    print("Copyright © 2026 Devin B. Royal. All Rights Reserved.")
    print(f"Running on http://{host}:{port}")
    app.run(host=host, port=port, debug=os.environ.get("DEBUG", "").lower() == "true")

# Copyright © 2026 Devin B. Royal. All Rights Reserved.
