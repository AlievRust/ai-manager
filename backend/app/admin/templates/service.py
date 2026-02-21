SERVICE_HTML = r"""
<div class="card">
  <h1>Служебные настройки</h1>
  <p class="muted">
    Telegram/LLM реквизиты. Секреты не отображаются (маска). Если оставить секрет пустым — он не изменится.
  </p>

  <div class="row" style="align-items:center;gap:10px;">
    <button class="btn" id="reloadBtn">Обновить</button>
    <button class="btn" id="saveBtn">Сохранить</button>
    <span class="tiny" id="status"></span>
  </div>
  <br>
  <div class="row" style="align-items:center;gap:10px;">
    <button type="button" class="btn btn-outline-secondary" id="btnLogs">Логи</button>
  </div>

  <div id="err" class="err"></div>
  <div id="ok" class="ok"></div>
</div>

<div class="card">
  <h2>Telegram</h2>

  <label style="display:flex;gap:10px;align-items:center;font-weight:600;margin:0;">
    <input type="checkbox" id="tg_enabled"/>
    Включить отправку в Telegram
  </label>

  <label style="margin-top:12px;">Chat ID</label>
  <input type="text" id="tg_chat" placeholder="-1001234567890"/>

  <label>Bot Token (секрет)</label>
  <input type="text" id="tg_token" placeholder="оставьте пустым, чтобы не менять"/>
  <div class="tiny" id="tg_token_hint"></div>
  <div class="tiny">Если в ответе “********” — секрет сохранён, но не показывается.</div>
</div>

<div class="card">
  <h2>LLM</h2>

  <label style="display:flex;gap:10px;align-items:center;font-weight:600;margin:0;">
    <input type="checkbox" id="llm_enabled"/>
    <div class="tiny" id="ya_key_hint"></div>
    Включить LLM (только product_info)
  </label>

  <label style="margin-top:12px;">Provider</label>
  <select id="llm_provider">
    <option value="yandex">yandex</option>
  </select>

  <label>Yandex Folder ID</label>
  <input type="text" id="ya_folder" placeholder="b1g..."/>

  <label>Yandex Model</label>
  <select id="ya_model_name">
    <option value="yandexgpt">yandexgpt</option>
    <option value="yandexgpt-lite">yandexgpt-lite</option>
  </select>

  <div class="tiny">
    URI формируется автоматически: <span id="ya_uri_preview" class="mono"></span>
  </div>

  <label>Yandex API Key (секрет)</label>
  <input type="text" id="ya_key" placeholder="оставьте пустым, чтобы не менять"/>
  <div class="tiny">Если оставить пустым — ключ не изменится.</div>
</div>

<div class="card">
  <h2>Email</h2>

  <label style="display:flex;gap:10px;align-items:center;font-weight:600;margin:0;">
    <input type="checkbox" id="email_enabled"/>
    Включить отправку лидов на email
  </label>

  <div class="grid2" style="margin-top:12px;">
    <div>
      <label>SMTP Host</label>
      <input type="text" id="email_host" placeholder="smtp.gmail.com"/>
    </div>
    <div>
      <label>SMTP Port</label>
      <input type="text" id="email_port" placeholder="587"/>
    </div>
  </div>

  <div class="grid2">
    <div>
      <label>Username</label>
      <input type="text" id="email_user" placeholder="login"/>
    </div>
    <div>
      <label>Password (секрет)</label>
      <input type="text" id="email_pass" placeholder="оставьте пустым, чтобы не менять"/>
      <div class="tiny" id="email_pass_hint"></div>
      <div class="tiny">Если в ответе “********” — секрет сохранён, но не показывается.</div>
    </div>
  </div>

  <div class="grid2">
    <div>
      <label style="display:flex;gap:10px;align-items:center;font-weight:600;">
        <input type="checkbox" id="email_use_ssl"/>
        SSL (SMTP_SSL)
      </label>
    </div>
    <div>
      <label style="display:flex;gap:10px;align-items:center;font-weight:600;">
        <input type="checkbox" id="email_use_starttls"/>
        STARTTLS
      </label>
    </div>
  </div>

  <div class="grid2">
    <div>
      <label>From email</label>
      <input type="text" id="email_from" placeholder="no-reply@bbkinvest.ru"/>
    </div>
    <div>
      <label>To email</label>
      <input type="text" id="email_to" placeholder="sales@bbkinvest.ru"/>
    </div>
  </div>

  <label>Subject template</label>
  <input type="text" id="email_subject" placeholder="Новая заявка: {{type}}"/>
  <div class="tiny">Можно использовать переменную {{type}}.</div>
</div>

<div class="card">
  <h2>Логи диалогов (Retention)</h2>

  <label style="display:flex;gap:10px;align-items:center;font-weight:600;margin:0;">
    <input type="checkbox" id="chatlogs_enabled"/>
    Включить хранение/очистку логов диалогов
  </label>

  <div class="grid2" style="margin-top:12px;">
    <div>
      <label>Хранить дней</label>
      <input type="text" id="chatlogs_days" placeholder="30"/>
      <div class="tiny">Сообщения старше этого срока будут удаляться автоматически.</div>
    </div>
    <div>
      <label>Час запуска (UTC)</label>
      <input type="text" id="chatlogs_hour" placeholder="3"/>
      <div class="tiny">0..23, выполняется раз в сутки по UTC.</div>
    </div>
  </div>
</div>


<!-- Logs modal -->
<div id="logsModal" style="display:none; position:fixed; inset:0; background:rgba(0,0,0,.5); z-index:9999;">
  <div style="background:#fff; width:min(1100px, 95vw); height:min(700px, 90vh); margin:5vh auto; border-radius:12px; overflow:hidden; box-shadow:0 10px 40px rgba(0,0,0,.2); display:flex; flex-direction:column;">
    
    <div style="display:flex; align-items:center; justify-content:space-between; padding:12px 14px; border-bottom:1px solid #eee;">
      <div style="display:flex; gap:8px; align-items:center;">
        <strong>Логи</strong>
        <span id="logsStatus" style="color:#666; font-size:12px;"></span>
      </div>
      <div style="display:flex; gap:8px; align-items:center;">
        <button type="button" id="btnLogsClose" class="btn btn-sm btn-outline-secondary">Закрыть</button>
      </div>
    </div>

    <div style="padding:10px 14px; border-bottom:1px solid #eee; display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
      <button type="button" class="btn btn-sm btn-outline-secondary" data-logfilter="RAG">RAG</button>
      <button type="button" class="btn btn-sm btn-outline-secondary" data-logfilter="Telegram">Telegram</button>
      <button type="button" class="btn btn-sm btn-outline-secondary" data-logfilter="Email">Email</button>
      <button type="button" class="btn btn-sm btn-outline-secondary" data-logfilter="WARNING">Warnings</button>
      <button type="button" class="btn btn-sm btn-outline-secondary" data-logfilter="ERROR">Errors</button>

      <div style="flex:1;"></div>

      <label style="font-size:12px; color:#666;">Строк:</label>
      <select id="logsLines" class="form-select form-select-sm" style="width:90px;">
        <option value="50">50</option>
        <option value="200" selected>200</option>
        <option value="500">500</option>
        <option value="1000">1000</option>
      </select>

      <input id="logsQuery" class="form-control form-control-sm" style="width:240px;" placeholder="фильтр (подстрока)">

      <button type="button" id="btnLogsRefresh" class="btn btn-sm btn-primary">Обновить</button>
      <button type="button" id="btnLogsCopy" class="btn btn-sm btn-outline-secondary">Копировать</button>
    </div>

    <div style="padding:0; flex:1; overflow:auto;">
      <pre id="logsBox" style="margin:0; padding:12px 14px; font-size:12px; line-height:1.35; white-space:pre-wrap; word-break:break-word;"></pre>
    </div>
  </div>
</div>


<script>
function byId(id){ return document.getElementById(id); }
function setErr(t){ byId('err').textContent = t || ''; }
function setOk(t){ byId('ok').textContent = t || ''; }
function setStatus(t){ byId('status').textContent = t || ''; }

let svc = null;

function ensureDefaults(s){
  s = s || {};
  s.telegram = s.telegram || {};
  s.llm = s.llm || {};
  s.email = s.email || {};
  if(typeof s.telegram.enabled === 'undefined') s.telegram.enabled = true;
  if(typeof s.llm.enabled === 'undefined') s.llm.enabled = true;
  if(typeof s.email.enabled === 'undefined') s.email.enabled = false;
  s.llm.yandex_model = s.llm.yandex_model || 'yandexgpt';
  if(typeof s.email.port === 'undefined') s.email.port = 587;
  if(typeof s.email.use_ssl === 'undefined') s.email.use_ssl = false;
  if(typeof s.email.use_starttls === 'undefined') s.email.use_starttls = true;
  s.email.subject_tpl = s.email.subject_tpl || 'Новая заявка: {{type}}';
  if(typeof s.chat_logs.enabled === 'undefined') s.chat_logs.enabled = true;
  if(typeof s.chat_logs.retention_days === 'undefined') s.chat_logs.retention_days = 30;
  if(typeof s.chat_logs.run_hour_utc === 'undefined') s.chat_logs.run_hour_utc = 3;
  return s;
}

function fill(){
  const s = ensureDefaults(svc);

  byId('tg_enabled').checked = !!s.telegram.enabled;
  byId('tg_chat').value = s.telegram.chat_id || '';
  // токен в ответе приходит "********" или null — показываем пустым, чтобы не перезатёрли
  // byId('tg_token').value = '';
  // token/key приходят с GET как "********" или null — показываем в hint, input оставляем пустым
  const tgMask = (s.telegram && s.telegram.bot_token) ? s.telegram.bot_token : null;
  byId('tg_token').value = '';
  byId('tg_token_hint').textContent = tgMask ? 'Токен сохранён: ********' : 'Токен не задан';

  byId('llm_enabled').checked = !!s.llm.enabled;
  byId('llm_provider').value = s.llm.provider || 'yandex';
// preview uri
  const folder = (s.llm.yandex_folder_id || '').trim();
  const model = (s.llm.yandex_model || 'yandexgpt').trim();
  byId('ya_uri_preview').textContent = folder ? (`gpt://${folder}/${model}`) : '—';
  //byId('ya_key').value = '';
  const yaMask = (s.llm && s.llm.yandex_api_key) ? s.llm.yandex_api_key : null;
  byId('ya_key').value = '';
  byId('ya_key_hint').textContent = yaMask ? 'Ключ сохранён: ********' : 'Ключ не задан';
  // Email
  byId('email_enabled').checked = !!s.email.enabled;
  byId('email_host').value = s.email.host || '';
  byId('email_port').value = (s.email.port != null) ? String(s.email.port) : '587';
  byId('email_user').value = s.email.username || '';
  const emMask = (s.email && s.email.password) ? s.email.password : null;
  byId('email_pass').value = '';
  byId('email_pass_hint').textContent = emMask ? 'Пароль сохранён: ********' : 'Пароль не задан';
  byId('email_use_ssl').checked = !!s.email.use_ssl;
  byId('email_use_starttls').checked = !!s.email.use_starttls;
  byId('email_from').value = s.email.from_email || '';
  byId('email_to').value = s.email.to_email || '';
  byId('email_subject').value = s.email.subject_tpl || 'Новая заявка: {{type}}';
  // Chat logs retention
  byId('chatlogs_enabled').checked = !!s.chat_logs.enabled;
  byId('chatlogs_days').value = (s.chat_logs.retention_days != null) ? String(s.chat_logs.retention_days) : '30';
  byId('chatlogs_hour').value = (s.chat_logs.run_hour_utc != null) ? String(s.chat_logs.run_hour_utc) : '3';
}

function collect(){
  const s = ensureDefaults(svc);

  const payload = {
    telegram: {
      enabled: !!byId('tg_enabled').checked,
      chat_id: (byId('tg_chat').value || '').trim() || null,
      bot_token: (byId('tg_token').value || '').trim() || null, // null => не менять (сервер решает)
    },
    llm: {
      enabled: !!byId('llm_enabled').checked,
      provider: (byId('llm_provider').value || 'yandex'),
      yandex_folder_id: (byId('ya_folder').value || '').trim() || null,
      yandex_model: (byId('ya_model_name').value || 'yandexgpt').trim() || 'yandexgpt',
      yandex_api_key: (byId('ya_key').value || '').trim() || null, // null => не менять
    },
    email: {
      enabled: !!byId('email_enabled').checked,
      host: (byId('email_host').value || '').trim() || null,
      port: parseInt((byId('email_port').value || '587').trim(), 10),
      username: (byId('email_user').value || '').trim() || null,
      password: (byId('email_pass').value || '').trim() || null, // null => не менять
      use_ssl: !!byId('email_use_ssl').checked,
      use_starttls: !!byId('email_use_starttls').checked,
      from_email: (byId('email_from').value || '').trim() || null,
      to_email: (byId('email_to').value || '').trim() || null,
      subject_tpl: (byId('email_subject').value || '').trim() || 'Новая заявка: {{type}}',
    },
    chat_logs: {
      enabled: !!byId('chatlogs_enabled').checked,
      retention_days: parseInt((byId('chatlogs_days').value || '30').trim(), 10),
      run_hour_utc: parseInt((byId('chatlogs_hour').value || '3').trim(), 10),
    }
  };

  return payload;
}

async function load(){
  setErr(''); setOk(''); setStatus('Загружаю...');
  const res = await fetch('/admin/service', {method:'GET'});
  if(!res.ok){
    setStatus('');
    setErr('Не удалось загрузить /admin/service: ' + res.status + ' ' + await res.text());
    return;
  }
  svc = await res.json();
  svc = ensureDefaults(svc);
  fill();
  setStatus('OK');
}

async function save(){
  setErr(''); setOk(''); setStatus('Сохраняю...');
  const payload = collect();

  const res = await fetch('/admin/service', {
    method:'PUT',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify(payload),
  });

  if(!res.ok){
    setStatus('');
    setErr('Ошибка сохранения: ' + res.status + ' ' + await res.text());
    return;
  }
  setStatus('');
  setOk('Сохранено ✅');
  await load();
}

byId('reloadBtn').addEventListener('click', load);
byId('saveBtn').addEventListener('click', save);

function updateUriPreview(){
  const folder = (byId('ya_folder').value || '').trim();
  const model = (byId('ya_model_name').value || 'yandexgpt').trim();
  byId('ya_uri_preview').textContent = folder ? (`gpt://${folder}/${model}`) : '—';
}
byId('ya_folder').addEventListener('input', updateUriPreview);
byId('ya_model_name').addEventListener('change', updateUriPreview);

// logging ->

(function () {
  const modal = document.getElementById('logsModal');
  const btnOpen = document.getElementById('btnLogs');
  const btnClose = document.getElementById('btnLogsClose');
  const btnRefresh = document.getElementById('btnLogsRefresh');
  const btnCopy = document.getElementById('btnLogsCopy');
  const box = document.getElementById('logsBox');
  const status = document.getElementById('logsStatus');
  const linesSel = document.getElementById('logsLines');
  const qInput = document.getElementById('logsQuery');

  let currentFilter = 'RAG';

  function openModal() {
    modal.style.display = 'block';
  }
  function closeModal() {
    modal.style.display = 'none';
  }

  async function loadLogs() {
    const lines = linesSel ? linesSel.value : 200;
    const qUser = (qInput && qInput.value) ? qInput.value.trim() : '';
    const q = [currentFilter, qUser].filter(Boolean).join(' ');
    const url = `/admin/logs?lines=${encodeURIComponent(lines)}&q=${encodeURIComponent(q)}`;

    status.textContent = 'загрузка...';
    box.textContent = '';

    try {
      const r = await fetch(url, { credentials: 'same-origin' });
      const t = await r.text();

      if (!r.ok) {
        status.textContent = `ошибка: ${r.status}`;
        box.textContent = t || 'Ошибка загрузки логов';
        return;
      }

      status.textContent = `ok (${lines} строк, фильтр: ${q || '—'})`;
      box.textContent = t;
      // Скролл вниз — чаще полезно
      const parent = box.parentElement;
      if (parent) parent.scrollTop = parent.scrollHeight;
    } catch (e) {
      status.textContent = 'ошибка сети';
      box.textContent = String(e);
    }
  }

  function copyLogs() {
    const txt = box.textContent || '';
    if (!txt) return;
    navigator.clipboard.writeText(txt).then(() => {
      status.textContent = 'скопировано';
      setTimeout(() => status.textContent = '', 1200);
    }).catch(() => {
      // fallback
      const ta = document.createElement('textarea');
      ta.value = txt;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
      status.textContent = 'скопировано';
      setTimeout(() => status.textContent = '', 1200);
    });
  }

  // bind
  if (btnOpen) btnOpen.addEventListener('click', () => { openModal(); loadLogs(); });
  if (btnClose) btnClose.addEventListener('click', closeModal);
  if (btnRefresh) btnRefresh.addEventListener('click', loadLogs);
  if (btnCopy) btnCopy.addEventListener('click', copyLogs);

  // filter buttons
  document.querySelectorAll('[data-logfilter]').forEach(btn => {
    btn.addEventListener('click', () => {
      currentFilter = btn.getAttribute('data-logfilter') || '';
      loadLogs();
    });
  });

  // close on overlay click
  modal.addEventListener('click', (e) => {
    if (e.target === modal) closeModal();
  });

  // ESC close
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && modal.style.display === 'block') closeModal();
  });
})();

// logging <-

load();
</script>
"""