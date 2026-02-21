LEADS_HTML = r"""
<div class="card">
  <h1>Заявки</h1>
  <p>Время хранения информации в этой таблице 96 часов!</p>
  <p class="muted">Фильтры + таблица. Нажмите “Открыть” для просмотра деталей (анкета + tracking).</p>

  <div class="row" style="align-items:flex-end;">
    <div style="flex:2;min-width:240px;">
      <label>Поиск (телефон/имя)</label>
      <input id="q" type="text" placeholder="+7999... или Иван"/>
    </div>

    <div style="flex:1;min-width:160px;">
      <label>Тип</label>
      <select id="lead_type">
        <option value="">Все</option>
        <option value="loan_phys">loan_phys</option>
        <option value="loan_business">loan_business</option>
        <option value="invest">invest</option>
      </select>
    </div>

    <div style="flex:1;min-width:160px;">
      <label>Source</label>
      <input id="source" type="text" placeholder="widget / tg / ..."/>
    </div>

    <div style="flex:1;min-width:160px;">
      <label>Telegram</label>
      <select id="tg">
        <option value="">Все</option>
        <option value="true">Отправлено</option>
        <option value="false">Не отправлено</option>
      </select>
    </div>

    <div style="flex:0;min-width:140px;">
      <button class="btn" id="apply">Показать</button>
    </div>
  </div>

  <div class="row" style="align-items:flex-end;margin-top:10px;">
    <div style="flex:1;min-width:200px;">
      <label>Дата с (YYYY-MM-DD)</label>
      <input id="date_from" type="text" placeholder="2026-02-01"/>
    </div>
    <div style="flex:1;min-width:200px;">
      <label>Дата по (YYYY-MM-DD)</label>
      <input id="date_to" type="text" placeholder="2026-02-01"/>
    </div>

    <div style="flex:0;min-width:140px;">
      <button class="btn2" id="reset">Сброс</button>
    </div>

    <div style="flex:1;">
      <div class="tiny" id="meta"></div>
    </div>
  </div>

  <div id="err" class="err"></div>

  <div style="overflow:auto;margin-top:12px;">
    <table style="width:100%;border-collapse:collapse;min-width:900px;">
      <thead>
        <tr>
          <th style="text-align:left;border-bottom:1px solid #eee;padding:8px;">Дата</th>
          <th style="text-align:left;border-bottom:1px solid #eee;padding:8px;">Тип</th>
          <th style="text-align:left;border-bottom:1px solid #eee;padding:8px;">Телефон</th>
          <th style="text-align:left;border-bottom:1px solid #eee;padding:8px;">Имя</th>
          <th style="text-align:left;border-bottom:1px solid #eee;padding:8px;">Сумма</th>
          <th style="text-align:left;border-bottom:1px solid #eee;padding:8px;">Source</th>
          <th style="text-align:left;border-bottom:1px solid #eee;padding:8px;">TG</th>
          <th style="text-align:left;border-bottom:1px solid #eee;padding:8px;">Действия</th>
        </tr>
      </thead>
      <tbody id="rows"></tbody>
    </table>
  </div>

  <div class="row" style="margin-top:12px;align-items:center;">
    <button class="btn2" id="prev">← Назад</button>
    <button class="btn2" id="next">Вперёд →</button>
    <div class="tiny" id="page"></div>
  </div>
</div>

<script>
const el = (id)=>document.getElementById(id);
let offset = 0;
const limit = 50;
let total = 0;

function esc(s){ return (s||'').toString().replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'); }

function buildParams(){
  const p = new URLSearchParams();
  const q = el('q').value.trim();
  const lead_type = el('lead_type').value.trim();
  const source = el('source').value.trim();
  const tg = el('tg').value;
  const df = el('date_from').value.trim();
  const dt = el('date_to').value.trim();

  if(q) p.set('query', q);
  if(lead_type) p.set('lead_type', lead_type);
  if(source) p.set('source', source);
  if(tg === 'true') p.set('telegram_sent', 'true');
  if(tg === 'false') p.set('telegram_sent', 'false');
  if(df) p.set('date_from', df);
  if(dt) p.set('date_to', dt);

  p.set('limit', String(limit));
  p.set('offset', String(offset));
  return p;
}

async function load(){
  el('err').textContent = '';
  el('rows').innerHTML = '';
  el('meta').textContent = 'Загрузка...';

  const res = await fetch('/admin/leads?' + buildParams().toString());
  if(!res.ok){
    el('meta').textContent = '';
    el('err').textContent = 'Ошибка загрузки: ' + res.status + ' ' + await res.text();
    return;
  }
  const data = await res.json();
  total = data.total || 0;

  el('meta').textContent = `Всего: ${total}, показано: ${data.items.length}, offset=${offset}`;
  el('page').textContent = `Страница: ${Math.floor(offset/limit)+1} / ${Math.max(1, Math.ceil(total/limit))}`;

  const rows = data.items || [];
  if(!rows.length){
    el('rows').innerHTML = '<tr><td colspan="8" style="padding:12px" class="muted">Ничего не найдено</td></tr>';
    return;
  }

  let html = '';
  for(const r of rows){
    const tg = r.telegram_sent ? '<span class="pill">sent</span>' : '<span class="pill">no</span>';
    html += `
      <tr data-id="${r.id}">
        <td style="border-bottom:1px solid #f3f3f3;padding:8px;">${esc(r.created_at||'')}</td>
        <td style="border-bottom:1px solid #f3f3f3;padding:8px;">${esc(r.lead_type||'')}</td>
        <td style="border-bottom:1px solid #f3f3f3;padding:8px;">${esc(r.phone||'')}</td>
        <td style="border-bottom:1px solid #f3f3f3;padding:8px;">${esc(r.name||'')}</td>
        <td style="border-bottom:1px solid #f3f3f3;padding:8px;">${esc(r.amount||'')}</td>
        <td style="border-bottom:1px solid #f3f3f3;padding:8px;">${esc(r.source||'')}</td>
        <td style="border-bottom:1px solid #f3f3f3;padding:8px;">${tg}</td>
        <td style="border-bottom:1px solid #f3f3f3;padding:8px;">
          <button class="btn2" onclick="toggleDetails('${r.id}')">Открыть</button>
          <button class="btn2 btnDanger" onclick="deleteLead('${r.id}')">Удалить</button>
        </td>
      </tr>
      <tr id="d_${r.id}" style="display:none;">
        <td colspan="8" style="padding:10px;background:#fafafa;border-bottom:1px solid #f3f3f3;">
          <div class="tiny">Загрузка деталей...</div>
        </td>
      </tr>
    `;
  }
  el('rows').innerHTML = html;
}

async function deleteLead(id){
  if(!confirm('Удалить заявку? Действие необратимо.')) return;

  const res = await fetch('/admin/leads/' + encodeURIComponent(id), { method: 'DELETE' });
  if(!res.ok){
    el('err').textContent = 'Ошибка удаления: ' + res.status + ' ' + await res.text();
    return;
  }

  // закрыть детали, если открыты
  const detRow = document.getElementById('d_' + id);
  if(detRow) detRow.style.display = 'none';

  // обновить список
  load();
}

async function toggleDetails(id){
  const detRow = document.getElementById('d_' + id);
  if(!detRow) return;
  if(detRow.style.display === 'none'){
    detRow.style.display = '';
    // если уже грузили — не грузим второй раз
    if(detRow.dataset.loaded === '1') return;
    const res = await fetch('/admin/leads/' + encodeURIComponent(id));
    if(!res.ok){
      detRow.cells[0].innerHTML = '<div class="err">Ошибка деталей: ' + res.status + ' ' + esc(await res.text()) + '</div>';
      detRow.dataset.loaded = '1';
      return;
    }
    const x = await res.json();
    const data = x.data || {};
    const meta = x.meta || {};
    const utm = x.utm || {};

    detRow.cells[0].innerHTML = `
      <div class="row">
        <div style="flex:1;min-width:280px;">
          <div><b>Lead ID:</b> ${esc(x.id)}</div>
          <div><b>Session:</b> ${esc(x.session_id||'')}</div>
          <div><b>Type:</b> ${esc(x.lead_type||'')}</div>
          <div><b>Status:</b> ${esc(x.status||'')}</div>
          <div><b>TG:</b> ${x.telegram_sent ? 'sent' : 'no'}</div>
          ${x.telegram_error ? `<div class="err"><b>TG error:</b> ${esc(x.telegram_error)}</div>` : ``}
        </div>
        <div style="flex:1;min-width:280px;">
          <div class="pill">Анкета (data)</div>
          <pre style="white-space:pre-wrap;margin:8px 0 0;">${esc(JSON.stringify(data, null, 2))}</pre>
        </div>
        <div style="flex:1;min-width:280px;">
          <div class="pill">Tracking (meta/utm)</div>
          <pre style="white-space:pre-wrap;margin:8px 0 0;">${esc(JSON.stringify({utm, meta}, null, 2))}</pre>
        </div>
      </div>
    `;
    detRow.dataset.loaded = '1';
  } else {
    detRow.style.display = 'none';
  }
}

el('apply').addEventListener('click', ()=>{ offset = 0; load(); });
el('reset').addEventListener('click', ()=>{
  el('q').value=''; el('lead_type').value=''; el('source').value=''; el('tg').value='';
  el('date_from').value=''; el('date_to').value='';
  offset = 0; load();
});
el('prev').addEventListener('click', ()=>{
  offset = Math.max(0, offset - limit);
  load();
});
el('next').addEventListener('click', ()=>{
  if(offset + limit < total){
    offset += limit;
    load();
  }

});
load();

</script>
"""