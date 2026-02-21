SESSIONS_HTML = r"""
<div class="card">
  <h1>Диалоги</h1>
  <p class="muted">Сессии пользователей. По умолчанию — только без созданной заявки. Открывайте, чтобы видеть переписку.</p>

  <div class="row" style="align-items:flex-end;">
    <div style="flex:1;min-width:220px;">
      <label>State</label>
      <input id="state" type="text" placeholder="user_type_selection / data_collection / ..."/>
    </div>

    <div style="flex:1;min-width:160px;">
      <label>User type</label>
      <select id="user_type">
        <option value="">Все</option>
        <option value="loan">loan</option>
        <option value="invest">invest</option>
      </select>
    </div>

    <div style="flex:1;min-width:160px;">
      <label>Client type</label>
      <select id="client_type">
        <option value="">Все</option>
        <option value="phys">phys</option>
        <option value="business">business</option>
      </select>
    </div>

    <div style="flex:1;min-width:220px;">
      <label>Показывать</label>
      <select id="only_without_lead">
        <option value="true">Только без заявки</option>
        <option value="false">Все сессии</option>
      </select>
    </div>

    <div style="flex:0;min-width:140px;">
      <button class="btn" id="apply">Показать</button>
    </div>
  </div>

  <div id="tbl" class="card" style="padding:0;overflow:auto;"></div>

  <div class="row" style="justify-content:space-between;align-items:center;">
    <div class="muted" id="meta"></div>
    <div class="row" style="gap:8px;">
      <button class="btn" id="prev">Назад</button>
      <button class="btn" id="next">Вперёд</button>
    </div>
  </div>
</div>

<script>
let offset = 0;
const limit = 30;

function esc(s){
  return (s||"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
}

async function load(){
  const params = new URLSearchParams();
  params.set("limit", String(limit));
  params.set("offset", String(offset));
  params.set("only_without_lead", document.getElementById("only_without_lead").value);
  const st = document.getElementById("state").value.trim(); if(st) params.set("state", st);
  const ut = document.getElementById("user_type").value; if(ut) params.set("user_type", ut);
  const ct = document.getElementById("client_type").value; if(ct) params.set("client_type", ct);

  const r = await fetch("/admin/sessions?"+params.toString(), {headers: {"X-Admin": "1"}});
  const data = await r.json();

  const rows = data.items || [];
  let html = '<table class="table"><thead><tr>' +
    '<th>Когда</th><th>State</th><th>User</th><th>Client</th><th>Последнее</th><th></th>' +
    '</tr></thead><tbody>';

  for(const it of rows){
    html += '<tr>' +
      '<td class="muted">'+esc((it.last_ts||it.created_at||"").slice(0,19).replace("T"," "))+'</td>' +
      '<td>'+esc(it.state||"")+'</td>' +
      '<td>'+esc(it.user_type||"")+'</td>' +
      '<td>'+esc(it.client_type||"")+'</td>' +
      '<td class="muted">'+esc((it.last_text||"").slice(0,120))+'</td>' +
      '<td><a class="btn" href="/admin/ui/sessions/'+encodeURIComponent(it.id)+'">Открыть</a></td>' +
      '</tr>';
  }
  html += '</tbody></table>';

  document.getElementById("tbl").innerHTML = html;
  document.getElementById("meta").innerText = `Показано ${rows.length} из ${data.total || 0}`;
}

document.getElementById("apply").onclick = ()=>{ offset=0; load(); };
document.getElementById("prev").onclick = ()=>{ offset=Math.max(0, offset-limit); load(); };
document.getElementById("next").onclick = ()=>{ offset=offset+limit; load(); };

load();
</script>
"""
