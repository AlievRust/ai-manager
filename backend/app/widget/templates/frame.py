WIDGET_FRAME_HTML = r"""
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>BBK Invest Widget</title>
  <style>
      :root{
        --bg:#ffffff;
        --panel:#ffffff;
        --text:#111;
        --muted:#666;
        --border:#e6e6e6;

        /* BBK site theme */
        --accent:#EE8A2E;              /* оранжевый как на сайте */
        --accent-contrast:#fff;        /* текст/иконки на оранжевом */
        --assistant-bg:#f3f3f3;        /* пузырь ассистента */
        --avatar:url('');              /* зададим из JS */

        --shadow: 0 16px 48px rgba(0,0,0,.18);
      }
    html,body{height:100%;}
    body{margin:0;background:transparent;font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;color:var(--text);}
    .root{position:relative;
          width:100%;
          height:100%;}
    .fab{
      position:absolute;
      top:50%;
      left:50%;
      transform:translate(-50%, -50%);
      width:56px;height:56px;border-radius:999px;
      border:1px solid var(--border);
      background:var(--accent);color:var(--accent-contrast);
      display:flex;align-items:center;justify-content:center;
      cursor:pointer;user-select:none;
    }
    .fab:active{opacity: 0.92;}

    .msgTyping{
      background:var(--assistant-bg);border:1px solid var(--border);
      display:inline-flex;gap:10px;align-items:center;
    }
    .dots{display:inline-flex;gap:4px;align-items:center;}
    .dot{width:6px;height:6px;border-radius:999px;background:#999;opacity:.35;animation:blink 1.2s infinite;}
    .dot:nth-child(2){animation-delay:.2s}
    .dot:nth-child(3){animation-delay:.4s}
    @keyframes blink{0%,100%{opacity:.25}50%{opacity:1}}

    .panel{
      position:absolute;right:0;bottom:0;
      width:380px;max-width:100vw;
      height:560px;max-height:100vh;
      background:var(--panel);
      border:1px solid var(--border);
      border-radius:16px;
      overflow:hidden;
      box-shadow:var(--shadow);
      display:flex;flex-direction:column;
    }
    .hdr{
      padding:12px 12px;
      border-bottom:1px solid rgba(255,255,255,.18);
      display:flex;gap:10px;align-items:center;justify-content:space-between;
      background:var(--accent);
      color:var(--accent-contrast);
    }
    .sub{font-size:12px;color:rgba(255,255,255,.85)}
    .ttl{font-weight:800;font-size:14px;}
    .hdrL{display:flex;flex-direction:column;gap:2px;}
    .hdrR{display:flex;gap:8px;align-items:center;}
    .btnX{
      border:1px solid rgba(255,255,255,.35);
      background:transparent;
      color:var(--accent-contrast);
      border-radius:10px;
      padding:6px 10px;
      cursor:pointer;
    }
    .btnX:hover{background:rgba(255,255,255,.12)}

    .msgs{flex:1;overflow:auto;padding:12px;background:var(--bg)}
    .msg{max-width:85%;padding:10px 12px;border-radius:14px;margin:8px 0;white-space:pre-wrap;word-break:break-word;}
    .msgA{background:var(--assistant-bg);border:1px solid var(--border);}
    .msgU{margin-left:auto;background:var(--accent);color:var(--accent-contrast);}
    .tiny{font-size:12px;color:var(--muted)}

    .qr{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 0;}
    .qr button{border:1px solid var(--border);background:#fff;border-radius:999px;padding:8px 12px;cursor:pointer}
    .qr button:hover{background:#f7f7f7}

    .consent{border:1px solid var(--border);border-radius:14px;padding:12px;margin-top:10px;background:#fff;}
    .consent label{display:flex;gap:10px;align-items:flex-start;margin:8px 0;font-size:13px;}
    .consent a{color:var(--text)}
    .consent .go{margin-top:10px;width:100%;border:none;background:var(--accent);color:var(--accent-contrast);border-radius:12px;padding:10px 12px;cursor:pointer}
    .consent .go:disabled{opacity:.55;cursor:not-allowed}

    .composer{border-top:1px solid var(--border);padding:10px;background:#fff;}
    .row{display:flex;gap:8px;}
    .composer input{
      flex:1;border:1px solid var(--border);border-radius:12px;padding:10px 12px;
      font-size:14px;outline:none;
    }
    
    .avatar{
      width:48px;height:48px;border-radius:999px;
      background:#ddd;
      background-image:var(--avatar);
      background-size:cover;
      background-position:center;
      border:1px solid rgba(255,255,255,.35);
      flex:0 0 auto;
    }
    .hdrLeft{
      display:flex;gap:10px;align-items:center;
    }
    
    .composer button{border:none;background:var(--accent);color:var(--accent-contrast);border-radius:12px;padding:10px 12px;cursor:pointer}
    .composer button:disabled{opacity:.55;cursor:not-allowed}
    .err{margin-top:8px;color:#b00020;font-size:12px;white-space:pre-wrap}

    @media (max-width:480px){
      .panel{width:100vw;height:100vh;border-radius:0;}
      .fab{right:12px;bottom:12px;}
    }
  </style>
</head>
<body>
  <div class="root" id="root">
    <div class="fab" id="fab" title="Открыть чат" aria-label="Открыть чат">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M4 4h16v12H7l-3 3V4z" stroke="white" stroke-width="2" stroke-linejoin="round"/>
      </svg>
    </div>
    <div class="panel" id="panel" style="display:none">
      <div class="hdr">
        <div class="hdrLeft">
          <div class="avatar" id="avatar"></div>
          <div class="hdrL">
            <div class="ttl">Ксения</div>
            <div class="sub" id="sub">Ваш консультант в BBKInvest</div>
          </div>
        </div>

        <div class="hdrR">
          <button class="btnX" id="restart" title="Начать заново">↻</button>
          <button class="btnX" id="close" title="Свернуть">✕</button>
        </div>
      </div>

      <div class="msgs" id="msgs"></div>

      <div class="composer">
        <div class="row">
          <input id="inp" type="text" placeholder="Напишите сообщение..." />
          <button id="send">Отправить</button>
        </div>
        <div class="err" id="err"></div>
      </div>
    </div>
  </div>

  <script>
    const qp = new URLSearchParams(location.search);
    const SOURCE = qp.get('source') || 'widget';
    const PAGE_URL = qp.get('page') || '';

    
    // === BBKInvest theme (prod values) ===
    document.documentElement.style.setProperty('--accent', '#EE8A2E');
    document.documentElement.style.setProperty('--accent-contrast', '#ffffff');
    document.documentElement.style.setProperty(
      '--avatar',
      "url('https://cm4-production-assets.s3.amazonaws.com/1713053696833-1chill.png')"
    );
    
    
    let sessionId = null;
    let lastUi = null;
    let opened = false;

    const el = (id) => document.getElementById(id);
    const msgs = el('msgs');

    function postResize(w, h){
      try{ window.parent?.postMessage({type:'bbk_widget_resize', w, h}, '*'); } catch(e) {}
    }

    function openPanel(){
      opened = true;
      el('fab').style.display = 'none';
      el('panel').style.display = 'flex';

      const isMobile = window.matchMedia('(max-width:480px)').matches;
      if(isMobile){
        postResize('100vw','100vh');
      } else {
        postResize(392, 572);
      }
      if(!sessionId){ start(); }
      setTimeout(()=> el('inp')?.focus(), 50);
    }

    function closePanel(){
      opened = false;
      el('panel').style.display = 'none';
      el('fab').style.display = 'flex';
      postResize(64,64);
    }

    function setErr(t){ el('err').textContent = t || ''; }

    function appendMsg(text, who){
      const d = document.createElement('div');
      d.className = 'msg ' + (who === 'user' ? 'msgU' : 'msgA');
      d.textContent = text || '';
      msgs.appendChild(d);
      msgs.scrollTop = msgs.scrollHeight;
    }

function sleep(ms){ return new Promise(r=>setTimeout(r, ms)); }
function randInt(min, max){ return Math.floor(min + Math.random() * (max - min + 1)); }

let typingNode = null;
let typingFailSafeTimer = null;

// Создаём/показываем typing
function showTyping(){
  if(typingNode) return;
  typingNode = document.createElement('div');
  typingNode.className = 'msg msgTyping';
  typingNode.innerHTML = `
    <span>Ксения печатает</span>
    <span class="dots"><span class="dot"></span><span class="dot"></span><span class="dot"></span></span>
  `;
  msgs.appendChild(typingNode);
  msgs.scrollTop = msgs.scrollHeight;

  // защита от вечного зависания
  typingFailSafeTimer = setTimeout(()=>hideTyping(true), 25000);
}

// Убираем typing
function hideTyping(force){
  if(!typingNode) return;
  if(typingFailSafeTimer){ clearTimeout(typingFailSafeTimer); typingFailSafeTimer=null; }
  typingNode.remove();
  typingNode = null;
}

// --- ПУЛЬСАЦИЯ typing: то есть, то нет ---
// Возвращает stop() функцию
function startTypingPulse(totalMs){
  // гарантируем, что в начале “печатает” видно
  showTyping();

  let stopped = false;
  let timer = null;
  const endAt = Date.now() + totalMs;

  function tick(){
    if(stopped) return;
    const now = Date.now();
    if(now >= endAt) return;

    // Случайно делаем “пауза” (пропадает) и “пишет” (появляется)
    // on: 700–1600ms, off: 250–900ms
    const onMs = randInt(700, 1600);
    const offMs = randInt(250, 900);

    // 70% времени показываем typing, 30% прячем (чтобы не было “мигающего” эффекта)
    const hideNow = (Math.random() < 0.30);

    if(hideNow) hideTyping(true);
    else showTyping();

    // следующий шаг
    const step = hideNow ? offMs : onMs;
    timer = setTimeout(tick, step);
  }

  tick();

  return function stop(){
    stopped = true;
    if(timer) clearTimeout(timer);
    // оставляем на экране? лучше убрать — мы убираем перед показом ответа
  };
}


    function clearUiBlocks(){
      const oldQr = msgs.querySelector('.qr');
      if(oldQr) oldQr.remove();
      const oldConsent = msgs.querySelector('.consent');
      if(oldConsent) oldConsent.remove();
    }

    function renderQuickReplies(ui){
  const qr = ui?.quick_replies || [];
  if(!qr.length) return;

  const wrap = document.createElement('div');
  wrap.className = 'qr';

  for(const b of qr){
    const btn = document.createElement('button');
    const title = (b.title || b.text || b.label || b.id || '').toString();
    const value = (b.id || b.value || title).toString();

    btn.textContent = title;
    btn.onclick = async ()=> {
      // В чат рисуем title (красиво), в API отправляем value (id)
      await sendMessage(value, { displayText: title, silentUserEcho: false });
    };
    wrap.appendChild(btn);
  }
  msgs.appendChild(wrap);
  msgs.scrollTop = msgs.scrollHeight;
}

    function renderConsent(ui){
      const c = ui?.consent;
      if(!c) return;

      const box = document.createElement('div');
      box.className = 'consent';
      box.innerHTML = `<div style="font-weight:800">Согласие на обрабоку ПД</div><div class="tiny">Нужно подтвердить, чтобы продолжить</div>`;

      const state = {};
      const requiredIds = [];
      for(const it of (c.items || [])){
        state[it.id] = false;
        requiredIds.push(it.id);
        const row = document.createElement('label');
        row.innerHTML = `<input type="checkbox" data-id="${it.id}" /> <span>${it.label || it.id} <a href="${it.url || '#'}" target="_blank" rel="noopener" class="tiny">(ссылка)</a></span>`;
        row.querySelector('input').addEventListener('change', (e)=>{
          state[it.id] = e.target.checked;
          btn.disabled = !requiredIds.every((id)=>state[id]);
        });
        box.appendChild(row);
      }

      const btn = document.createElement('button');
      btn.className = 'go';
      btn.textContent = c.button_text || 'Продолжить';
      btn.disabled = true;
      btn.onclick = async ()=>{
        await sendConsent(state);
      };
      box.appendChild(btn);

      msgs.appendChild(box);
      msgs.scrollTop = msgs.scrollHeight;
    }

    function applyInputMode(ui){
      const enabled = ui?.input_enabled;
      const ph = ui?.input_placeholder;
      const inp = el('inp');
      const btn = el('send');
      if(typeof enabled === 'boolean'){
        inp.disabled = !enabled;
        btn.disabled = !enabled;
        if(!enabled) inp.value = '';
      } else {
        inp.disabled = false;
        btn.disabled = false;
      }
      if(typeof ph === 'string') inp.placeholder = ph;
    }

    function applyResponse(resp){
      sessionId = resp.session_id || sessionId;
      const arr = resp.messages || [];
      for(const m of arr){
        if(m?.text) appendMsg(m.text, 'assistant');
      }
      lastUi = resp.ui || null;
      clearUiBlocks();
      renderQuickReplies(lastUi);
      renderConsent(lastUi);
      applyInputMode(lastUi);
    }

    async function api(path, payload){
      const res = await fetch(path, {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify(payload || {})
      });
      if(!res.ok){
        const txt = await res.text();
        throw new Error(`HTTP ${res.status}: ${txt}`);
      }
      return await res.json();
    }

    async function start(){
      setErr('');
      msgs.innerHTML = '';
      const meta = { source: SOURCE };
      if(PAGE_URL) meta.page_url = PAGE_URL;
      const data = await api('/chat/start', { meta });
      applyResponse(data);
    }

    async function restart(){
      setErr('');
      msgs.innerHTML = '';
      try{
        const data = await api('/chat/restart', { session_id: sessionId, tracking:{source: SOURCE, page_url: PAGE_URL} });
        applyResponse(data);
      } catch(e){
        await start();
      }
    }

    async function sendConsent(consent_items){
      setErr('');
      const data = await api('/chat/consent', { session_id: sessionId, consent_items });
      applyResponse(data);
    }

async function sendMessage(text, opts){
  opts = opts || {};
  const displayText = (opts.displayText ?? text);
  const silentUserEcho = !!opts.silentUserEcho;

  if(!text) return;
  setErr('');
  if(!sessionId) await start();

  if(!silentUserEcho){
    appendMsg(displayText, 'user');
  }

  const readDelay = randInt(1000, 3000);
  const typingDelay = randInt(3000, 7000);

  const requestPromise = api('/chat/message', { session_id: sessionId, message: text });

  let stopPulse = null;

  try{
    // “читает” (тишина)
    await sleep(readDelay);

    // “печатает…” с пульсацией
    stopPulse = startTypingPulse(typingDelay);
    await sleep(typingDelay);
    if(stopPulse){ stopPulse(); stopPulse=null; }

    // ждём ответ (если ответ задержался — оставим typing включённым)
    showTyping();
    const data = await requestPromise;

    hideTyping(true);
    applyResponse(data);
  } catch(e){
    if(stopPulse){ stopPulse(); stopPulse=null; }
    hideTyping(true);
    throw e;
  }
}


    el('fab').addEventListener('click', ()=> openPanel());
    el('close').addEventListener('click', ()=> closePanel());
    el('restart').addEventListener('click', ()=> restart().catch(e=>setErr(String(e.message||e))));
    el('send').addEventListener('click', async ()=>{
      const v = (el('inp').value || '').trim();
      if(!v) return;
      el('inp').value = '';
      try{ await sendMessage(v); }catch(e){ setErr(String(e.message||e)); }
    });
    el('inp').addEventListener('keydown', async (e)=>{
      if(e.key === 'Enter'){
        e.preventDefault();
        const v = (el('inp').value || '').trim();
        if(!v) return;
        el('inp').value = '';
        try{ await sendMessage(v); }catch(err){ setErr(String(err.message||err)); }
      }
    });

    postResize(64,64);
  </script>
</body>
</html>
"""
