WIDGET_HTML = r"""
<div class="card">
  <h1>Тест виджета</h1>
  <p class="muted">
    Здесь виджет отображается <b>в iframe</b> — максимально близко к тому, как он будет работать на сайте.
  </p>

  <div class="row" style="align-items:flex-end">
    <div style="flex:1;min-width:280px">
      <label>Параметр source</label>
      <input type="text" id="w_source" value="admin_widget"/>
      <div class="tiny">Пойдёт в tracking/meta, поможет отличать лиды с сайта и из админки.</div>
    </div>
    <div style="min-width:220px">
      <label>Режим предпросмотра</label>
      <select id="w_view">
        <option value="desktop" selected>Desktop (420×680)</option>
        <option value="mobile">Mobile (360×700)</option>
      </select>
    </div>
    <div>
      <button class="btn" id="w_reload">Перезагрузить iframe</button>
    </div>
  </div>

  <div class="card" style="background:#fafafa">
    <div class="tiny" style="margin-bottom:8px">Предпросмотр:</div>
    <div id="w_frame_wrap" style="display:flex;justify-content:center">
      <iframe id="w_iframe" title="BBK Widget" style="border:1px solid #ddd;border-radius:16px;width:420px;height:680px;background:#fff"></iframe>
    </div>
    <div class="tiny" style="margin-top:8px">Внутри iframe виджет стартует свернутым (кнопка 💬). Нажмите её, чтобы раскрыть чат.</div>
  </div>

  <hr/>

  <h3 style="margin:0 0 8px">Код для вставки на сайт</h3>
  <p class="tiny" style="margin-top:0">Скопируйте и вставьте перед <code>&lt;/body&gt;</code> на сайте. При необходимости поменяйте <code>data-source</code>.</p>
  <textarea id="w_embed" readonly style="min-height:120px"></textarea>
  <div class="row" style="margin-top:10px">
    <button class="btn2" id="w_copy">Скопировать</button>
    <span class="tiny" id="w_copy_ok"></span>
  </div>

  <div class="card" style="margin-top:12px">
    <div style="font-weight:800;margin-bottom:6px">Важно</div>
    <ul class="tiny" style="margin:0;padding-left:18px">
      <li>Виджет обращается к <code>/chat/*</code> на том же домене, где расположен backend.</li>
      <li>Если backend стоит на отдельном домене — используйте этот домен в embed-коде (мы берём его автоматически из текущего origin).</li>
      <li>Секретов в виджете нет: только публичные запросы к API.</li>
    </ul>
  </div>
</div>

<script>
function el(id){ return document.getElementById(id); }

function buildFrameUrl(){
  const source = (el('w_source').value || 'admin_widget').trim();
  const page = encodeURIComponent(window.location.href);
  return `/widget/frame?source=${encodeURIComponent(source)}&page=${page}`;
}

function applyView(){
  const v = el('w_view').value;
  const ifr = el('w_iframe');
  if(v === 'mobile'){
    ifr.style.width = '360px';
    ifr.style.height = '700px';
    ifr.style.borderRadius = '24px';
  } else {
    ifr.style.width = '420px';
    ifr.style.height = '680px';
    ifr.style.borderRadius = '16px';
  }
}

function reloadFrame(){
  applyView();
  el('w_iframe').src = buildFrameUrl();
  buildEmbed();
}

function buildEmbed(){
  const source = (el('w_source').value || 'site_widget').trim();
  const origin = window.location.origin;
  const code = `<!-- BBK Invest chat widget -->\n<script src="${origin}/widget/loader.js" data-source="${source}"></` + `script>\n<!-- /BBK Invest chat widget -->`;
  el('w_embed').value = code;
}

el('w_reload').addEventListener('click', reloadFrame);
el('w_view').addEventListener('change', reloadFrame);
el('w_source').addEventListener('change', reloadFrame);
el('w_source').addEventListener('keyup', (e)=>{ if(e.key==='Enter') reloadFrame(); });

el('w_copy').addEventListener('click', async ()=>{
  try{
    await navigator.clipboard.writeText(el('w_embed').value);
    el('w_copy_ok').textContent = 'Скопировано!';
    setTimeout(()=> el('w_copy_ok').textContent = '', 1500);
  }catch(e){
    el('w_copy_ok').textContent = 'Не удалось скопировать (ограничения браузера).';
  }
});

reloadFrame();
</script>
"""
