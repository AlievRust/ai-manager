# RAG Documents Admin Template

RAG_HTML = r"""
<div class="card">
  <h1>RAG — база знаний (документы)</h1>
  <p class="muted">
    Здесь вы загружаете документы для поиска. Текст разбивается на чанки, для каждого создаются эмбеддинги.
  </p>

  <div class="row" style="align-items:center;">
    <div class="pill">Всего: <b id="stat-total">-</b></div>
    <div class="pill">Активных: <b id="stat-enabled">-</b></div>
    <div class="pill">Чанков: <b id="stat-chunks">-</b></div>
  </div>
  <br>
  <div class="row" style="align-items:center;">
    <button class="btn" id="rag_save">Сохранить настройки</button>
    <button class="btn" id="rag_refresh">Обновить</button>
    <div class="tiny" id="rag_status" style="margin-left:8px;"></div>
  </div>

  <div id="rag_error" class="err" style="margin-top:10px;"></div>
  <div id="rag_success" class="ok" style="margin-top:10px;"></div>

  <hr/>

  <h3>Настройки RAG</h3>
  <div class="grid2">
    <div>
      <label style="display:flex;gap:10px;align-items:center;font-weight:600;margin:0;">
        <input type="checkbox" id="rag-enabled"/>
        Включить RAG поиск
      </label>
      <div class="muted" style="margin-top:6px;">Использовать документы при ответе LLM</div>
    </div>

    <div></div>

    <div>
      <label>Размер чанка (символов)</label>
      <input type="text" id="rag-chunk-size" placeholder="Например: 500"/>
      <div class="tiny">Рекомендуется 400–800</div>
    </div>
    <div>
      <label>Перекрытие чанков (символов)</label>
      <input type="text" id="rag-chunk-overlap" placeholder="Например: 50"/>
      <div class="tiny">Обычно 40–120</div>
    </div>

    <div>
      <label>Top K (сколько фрагментов брать)</label>
      <input type="text" id="rag-top-k" placeholder="Например: 3"/>
      <div class="tiny">1–5 обычно достаточно</div>
    </div>
    <div>
      <label>Мин. сходство</label>
      <input type="text" id="rag-min-sim" placeholder="Например: 0.35"/>
      <div class="tiny">0 означает “не фильтровать”</div>
    </div>

    <div>
      <label>Макс. символов в контексте</label>
      <input type="text" id="rag-max-chars" placeholder="Например: 2000"/>
      <div class="tiny">Чтобы промпт не раздувался</div>
    </div>
  </div>

  <hr/>

  <h3>Добавить документ</h3>

  <label>Название *</label>
  <input type="text" id="doc-title" placeholder="Например: Условия займов"/>

  <label>Описание</label>
  <input type="text" id="doc-description" placeholder="Кратко: что это за документ (опционально)"/>

  <label>Содержание (текст) *</label>
  <textarea id="doc-content" placeholder="Вставьте текст документа сюда..."></textarea>

  <div class="row" style="align-items:center;margin-top:10px;">
    <div style="flex:1;">
      <label style="display:flex;gap:10px;align-items:center;font-weight:600;margin:0;">
        <input type="checkbox" id="doc-enabled" checked/>
        Активировать документ сразу после загрузки
      </label>
      <div class="tiny">Отключенные документы не участвуют в поиске</div>
    </div>
    <div style="flex:0;">
      <button class="btn" id="doc_add">Добавить</button>
    </div>
  </div>

  <div class="tiny" id="doc_status" style="margin-top:8px;"></div>

  <hr/>

  <h3>Список документов</h3>
  <div id="documents-list" style="margin-top:12px;"></div>
</div>

<script>
function byId(id){ return document.getElementById(id); }
function setStatus(msg){ byId('rag_status').textContent = msg || ''; }
function setErr(msg){ byId('rag_error').textContent = msg || ''; }
function setOk(msg){ byId('rag_success').textContent = msg || ''; }
function setDocStatus(msg){ byId('doc_status').textContent = msg || ''; }

function escapeHtml(s){
  return (s || '').toString()
    .replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
    .replaceAll('"','&quot;');
}

async function apiJson(url, opts){
  const r = await fetch(url, opts || {headers: {"X-Admin":"1"}});
  const text = await r.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch(e) {}

  if(!r.ok){
    const detail = (data && data.detail) ? data.detail : text;
    throw new Error(r.status + " " + r.statusText + (detail ? (": " + detail) : ""));
  }
  return data;
}

let ragSettings = {};

async function loadSettings(){
  try{
    const data = await apiJson("/admin/content", {headers: {"X-Admin":"1"}});
    ragSettings = data.rag || {};

    byId("rag-enabled").checked = !!ragSettings.enabled;
    byId("rag-chunk-size").value = String(ragSettings.chunk_size ?? 500);
    byId("rag-chunk-overlap").value = String(ragSettings.chunk_overlap ?? 50);
    byId("rag-top-k").value = String(ragSettings.top_k ?? 3);
    byId("rag-min-sim").value = String(ragSettings.min_similarity ?? 0);
    byId("rag-max-chars").value = String(ragSettings.max_context_chars ?? 2000);
  }catch(e){
    console.error(e);
  }
}

async function saveSettings(){
  setErr(''); setOk('');
  setStatus('Сохраняю...');

  try{
    const data = await apiJson("/admin/content", {headers: {"X-Admin":"1"}});

    const payload = Object.assign({}, data, {
      rag: {
        enabled: byId("rag-enabled").checked,
        chunk_size: parseInt(byId("rag-chunk-size").value, 10),
        chunk_overlap: parseInt(byId("rag-chunk-overlap").value, 10),
        top_k: parseInt(byId("rag-top-k").value, 10),
        min_similarity: parseFloat(byId("rag-min-sim").value),
        max_context_chars: parseInt(byId("rag-max-chars").value, 10),
      }
    });

    await apiJson("/admin/content", {
      method: "PUT",
      headers: {"Content-Type":"application/json", "X-Admin":"1"},
      body: JSON.stringify(payload)
    });

    setOk("Настройки сохранены ✓");
    setStatus('');
    await loadSettings();
  }catch(e){
    setStatus('');
    setErr("Ошибка сохранения: " + e.message);
  }
}

async function loadStats(){
  try{
    const data = await apiJson("/admin/rag/stats", {headers: {"X-Admin":"1"}});
    byId("stat-total").textContent = String(data.total_documents || 0);
    byId("stat-enabled").textContent = String(data.enabled_documents || 0);
    byId("stat-chunks").textContent = String(data.total_chunks || 0);
  }catch(e){
    console.error(e);
  }
}

function renderDocs(items){
  const root = byId("documents-list");
  if(!items || !items.length){
    root.innerHTML = '<p class="muted">Пока нет документов. Добавьте первый документ выше.</p>';
    return;
  }

  let html = "";
  for(const doc of items){
    const statusText = doc.enabled ? "Активен" : "Отключен";
    const preview = escapeHtml((doc.content || "").slice(0, 180)) + ((doc.content || "").length > 180 ? "..." : "");
    const descHtml = doc.description ? ('<div class="muted" style="margin-top:4px">' + escapeHtml(doc.description) + '</div>') : '';
    const created = (doc.created_at || "").slice(0, 10);

    html += `
<div class="faq-item">
  <div class="row" style="align-items:center;">
    <div style="flex:1">
      <div class="pill">${statusText} · чанков: ${doc.chunk_count ?? "?"} · ${created}</div>
      <div style="margin-top:6px;"><b>${escapeHtml(doc.title || "")}</b></div>
      ${descHtml}
      <div class="tiny" style="margin-top:8px;">${preview}</div>
    </div>
  </div>

  <div class="faq-actions">
    <button class="btn2" onclick="toggleDoc('${doc.id}', ${doc.enabled ? 'false' : 'true'})">${doc.enabled ? "Отключить" : "Включить"}</button>
    <button class="btn2 btnDanger" onclick="deleteDoc('${doc.id}', '${escapeHtml(doc.title || "")}')">Удалить</button>
  </div>
</div>`;
  }

  root.innerHTML = html;
}

async function loadDocuments(){
  const root = byId("documents-list");
  setErr('');
  setStatus('Загружаю...');
  try{
    const items = await apiJson("/admin/rag", {headers: {"X-Admin":"1"}});
    renderDocs(items);
    setStatus('');
  }catch(e){
    setStatus('');
    root.innerHTML = '<p class="err">Ошибка загрузки документов: ' + escapeHtml(e.message) + '</p>';
  }
}

async function addDocument(){
  setErr(''); setOk('');
  setDocStatus('');

  const title = (byId("doc-title").value || "").trim();
  const description = (byId("doc-description").value || "").trim();
  const content = (byId("doc-content").value || "").trim();
  const enabled = !!byId("doc-enabled").checked;

  if(!title || !content){
    setDocStatus("Заполните название и содержание");
    return;
  }

  setDocStatus("Загрузка и обработка... (может занять время)");

  try{
    const chunkSize = ragSettings.chunk_size ?? 500;
    const chunkOverlap = ragSettings.chunk_overlap ?? 50;

    await apiJson("/admin/rag", {
      method: "POST",
      headers: {"Content-Type":"application/json", "X-Admin":"1"},
      body: JSON.stringify({
        title, description, content, enabled,
        chunk_size: chunkSize,
        chunk_overlap: chunkOverlap
      })
    });

    setOk("Документ добавлен ✓");
    setDocStatus("");

    byId("doc-title").value = "";
    byId("doc-description").value = "";
    byId("doc-content").value = "";

    await refreshAll();
  }catch(e){
    setErr("Ошибка добавления: " + e.message);
    setDocStatus("");
  }
}

async function deleteDoc(id, title){
  const ok = confirm('Удалить документ "' + title + '"? Все чанки и эмбеддинги будут удалены.');
  if(!ok) return;

  try{
    await apiJson("/admin/rag/" + id, {method:"DELETE", headers: {"X-Admin":"1"}});
    await refreshAll();
  }catch(e){
    alert("Ошибка: " + e.message);
  }
}

async function toggleDoc(id, enabled){
  try{
    await apiJson("/admin/rag/" + id + "/toggle", {
      method: "PATCH",
      headers: {"Content-Type":"application/json", "X-Admin":"1"},
      body: JSON.stringify({enabled})
    });
    await refreshAll();
  }catch(e){
    alert("Ошибка: " + e.message);
  }
}

async function refreshAll(){
  await loadStats();
  await loadDocuments();
}

byId("rag_refresh").addEventListener("click", refreshAll);
byId("rag_save").addEventListener("click", saveSettings);
byId("doc_add").addEventListener("click", addDocument);

loadSettings();
refreshAll();
</script>
"""
