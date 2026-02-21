FAQ_HTML = r"""
<div class="card">
  <h1>FAQ — база вопросов-ответов</h1>
  <p class="muted">CRUD по /admin/kb. Используется консультантом в режиме product_info.</p>

  <div class="row" style="align-items:flex-end;">
    <div style="flex:2;min-width:240px;">
      <label>Поиск</label>
      <input type="text" id="faq_query" placeholder="Например: ставка, срок, залог..."/>
    </div>
    <div style="flex:1;min-width:160px;">
      <label>Показать</label>
      <select id="faq_enabled" style="width:100%;box-sizing:border-box;border:1px solid #ccc;border-radius:10px;padding:10px;font-size:14px">
        <option value="">Все</option>
        <option value="true">Только включенные</option>
        <option value="false">Только выключенные</option>
      </select>
    </div>
    <div style="flex:0;min-width:140px;">
      <button class="btn" id="faq_refresh">Обновить</button>
    </div>
    <div class="tiny" id="faq_status" style="margin-left:8px;"></div>
  </div>

  <div id="faq_error" class="err"></div>
  <div id="faq_success" class="ok"></div>

  <div id="faq_list" style="margin-top:12px;"></div>

  <hr/>

  <h3>Добавить новый</h3>
  <label>Вопрос</label>
  <textarea id="faq_new_q" placeholder="Например: Какая минимальная сумма займа?"></textarea>

  <label>Ответ</label>
  <textarea id="faq_new_a" placeholder="Коротко и по делу, строго по БЗ"></textarea>

  <div class="row" style="align-items:center;margin-top:10px;">
    <div style="flex:1;">
      <label style="display:flex;gap:10px;align-items:center;font-weight:600;margin:0;">
        <input type="checkbox" id="faq_new_enabled" checked/>
        Включено
      </label>
    </div>
    <div style="flex:0;">
      <button class="btn" id="faq_add">Добавить</button>
    </div>
  </div>
</div>

<script>
function byId(id){ return document.getElementById(id); }
function faqStatus(msg){ byId('faq_status').textContent = msg || ''; }
function faqErr(msg){ byId('faq_error').textContent = msg || ''; }
function faqOk(msg){ byId('faq_success').textContent = msg || ''; }

let faqItems = [];
let faqOffset = 0;
const faqLimit = 20;

function escapeHtml(s){
  return (s || '').toString()
    .replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
}

async function faqFetchList(reset=true){
  faqErr(''); faqOk('');
  faqStatus('Загружаю...');
  if(reset){ faqOffset = 0; faqItems = []; }

  const q = (byId('faq_query').value || '').trim();
  const enVal = byId('faq_enabled').value; // "", "true", "false"

  const params = new URLSearchParams();
  if(q) params.set('query', q);
  if(enVal === 'true') params.set('enabled', 'true');
  if(enVal === 'false') params.set('enabled', 'false');
  params.set('limit', String(faqLimit));
  params.set('offset', String(faqOffset));

  const res = await fetch('/admin/kb?' + params.toString(), {method:'GET'});
  if(!res.ok){
    faqStatus('');
    faqErr('Не удалось загрузить FAQ: ' + res.status + ' ' + await res.text());
    return;
  }
  const data = await res.json();
  const items = (data.items || []);
  if(reset) faqItems = items;
  else faqItems = faqItems.concat(items);

  faqStatus(items.length ? '' : 'Ничего не найдено');
  renderFaqList(items.length === faqLimit);
}

function renderFaqList(hasMore){
  const root = byId('faq_list');
  if(!root) return;

  if(!faqItems.length){
    root.innerHTML = '<p class="muted">Пока нет записей. Добавьте первый вопрос-ответ ниже.</p>';
    return;
  }

  let html = '';
  for(const it of faqItems){
    html += `
<div class="faq-item" data-id="${it.id}">
  <div class="row" style="align-items:center;">
    <div style="flex:1">
      <div class="pill">${it.enabled ? 'Включено' : 'Выключено'} · ${it.updated_at ? escapeHtml(it.updated_at) : ''}</div>
      <div style="margin-top:6px;"><b>Q:</b> <span class="faq-q">${escapeHtml(it.question)}</span></div>
      <div style="margin-top:6px;"><b>A:</b> <span class="faq-a">${escapeHtml(it.answer)}</span></div>
    </div>
  </div>

  <div class="faq-actions">
    <button class="btn2" onclick="faqBeginEdit('${it.id}')">Редактировать</button>
    <button class="btn2" onclick="faqToggle('${it.id}', ${it.enabled ? 'false' : 'true'})">${it.enabled ? 'Выключить' : 'Включить'}</button>
    <button class="btn2 btnDanger" onclick="faqDelete('${it.id}')">Удалить</button>
  </div>

  <div class="faq-edit" style="display:none;margin-top:10px;">
    <label>Вопрос</label>
    <textarea class="faq-edit-q"></textarea>
    <label>Ответ</label>
    <textarea class="faq-edit-a"></textarea>
    <div class="row" style="align-items:center;margin-top:8px;">
      <label style="display:flex;gap:10px;align-items:center;font-weight:600;margin:0;">
        <input type="checkbox" class="faq-edit-enabled"/>
        Включено
      </label>
      <div style="flex:0;margin-left:auto;">
        <button class="btn2" onclick="faqCancelEdit('${it.id}')">Отмена</button>
        <button class="btn2" onclick="faqSaveEdit('${it.id}')">Сохранить</button>
      </div>
    </div>
    <div class="tiny faq-edit-status"></div>
  </div>
</div>`;
  }

  if(hasMore){
    html += `<button class="btn2" id="faq_more">Показать ещё</button>`;
  }
  root.innerHTML = html;

  const more = document.getElementById('faq_more');
  if(more){
    more.addEventListener('click', async () => {
      faqOffset += faqLimit;
      await faqFetchList(false);
    });
  }
}

function _findFaqEl(id){
  return document.querySelector(`.faq-item[data-id="${id}"]`);
}

function faqBeginEdit(id){
  const el = _findFaqEl(id);
  if(!el) return;
  const item = faqItems.find(x => x.id === id);
  if(!item) return;

  const box = el.querySelector('.faq-edit');
  box.style.display = 'block';
  el.querySelector('.faq-edit-q').value = item.question || '';
  el.querySelector('.faq-edit-a').value = item.answer || '';
  el.querySelector('.faq-edit-enabled').checked = !!item.enabled;
  el.querySelector('.faq-edit-status').textContent = '';
}

function faqCancelEdit(id){
  const el = _findFaqEl(id);
  if(!el) return;
  const box = el.querySelector('.faq-edit');
  box.style.display = 'none';
}

async function faqSaveEdit(id){
  const el = _findFaqEl(id);
  if(!el) return;
  const statusEl = el.querySelector('.faq-edit-status');
  statusEl.textContent = 'Сохраняю...';

  const q = (el.querySelector('.faq-edit-q').value || '').trim();
  const a = (el.querySelector('.faq-edit-a').value || '').trim();
  const enabled = !!el.querySelector('.faq-edit-enabled').checked;
  if(!q || !a){
    statusEl.textContent = 'Вопрос и ответ обязательны.';
    return;
  }

  const res = await fetch('/admin/kb/' + encodeURIComponent(id), {
    method:'PUT',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({question:q, answer:a, enabled}),
  });
  if(!res.ok){
    statusEl.textContent = 'Ошибка: ' + res.status + ' ' + await res.text();
    return;
  }

  const idx = faqItems.findIndex(x => x.id === id);
  if(idx >= 0){
    faqItems[idx].question = q;
    faqItems[idx].answer = a;
    faqItems[idx].enabled = enabled;
    faqItems[idx].updated_at = new Date().toISOString();
  }
  statusEl.textContent = 'Сохранено ✅';
  setTimeout(()=>{ faqCancelEdit(id); faqFetchList(true); }, 200);
}

async function faqToggle(id, enabled){
  faqErr(''); faqOk('');
  const res = await fetch('/admin/kb/' + encodeURIComponent(id), {
    method:'PUT',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({enabled: !!enabled}),
  });
  if(!res.ok){
    faqErr('Ошибка переключения: ' + res.status + ' ' + await res.text());
    return;
  }
  await faqFetchList(true);
}

async function faqDelete(id){
  faqErr(''); faqOk('');
  if(!confirm('Удалить этот вопрос-ответ?')) return;
  const res = await fetch('/admin/kb/' + encodeURIComponent(id), {method:'DELETE'});
  if(!res.ok){
    faqErr('Ошибка удаления: ' + res.status + ' ' + await res.text());
    return;
  }
  faqOk('Удалено ✅');
  await faqFetchList(true);
}

async function faqAdd(){
  faqErr(''); faqOk('');
  faqStatus('');

  const q = (byId('faq_new_q').value || '').trim();
  const a = (byId('faq_new_a').value || '').trim();
  const enabled = !!byId('faq_new_enabled').checked;
  if(!q || !a){
    faqErr('Нужны и вопрос, и ответ.');
    return;
  }
  faqStatus('Добавляю...');

  const res = await fetch('/admin/kb', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({question:q, answer:a, enabled}),
  });
  if(!res.ok){
    faqStatus('');
    faqErr('Ошибка добавления: ' + res.status + ' ' + await res.text());
    return;
  }
  byId('faq_new_q').value = '';
  byId('faq_new_a').value = '';
  byId('faq_new_enabled').checked = true;

  faqStatus('');
  faqOk('Добавлено ✅');
  await faqFetchList(true);
}

byId('faq_refresh').addEventListener('click', () => faqFetchList(true));
byId('faq_add').addEventListener('click', faqAdd);
byId('faq_query').addEventListener('keydown', (e) => {
  if(e.key === 'Enter'){ e.preventDefault(); faqFetchList(true); }
});
byId('faq_enabled').addEventListener('change', () => faqFetchList(true));

faqFetchList(true);
</script>
"""