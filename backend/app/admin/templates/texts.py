TEXTS_HTML = r"""
<div class="card">
  <h1>Тексты и вопросы анкеты</h1>
  <p class="muted">Дисклеймер, согласия, системные сообщения, системный промпт, правила консультации, быстрые ответы и вопросы data_collection.</p>

  <div class="row" style="align-items:center;gap:10px;">
    <button class="btn" id="reloadBtn">Обновить</button>
    <button class="btn" id="saveBtn">Сохранить</button>
    <span class="tiny" id="status"></span>
  </div>

  <div id="err" class="err"></div>
  <div id="ok" class="ok"></div>
</div>

<div class="card">
  <h2>Дисклеймер и согласия</h2>

  <label>Текст дисклеймера</label>
  <textarea id="d_text"></textarea>

  <label>Текст кнопки</label>
  <input type="text" id="d_btn"/>

  <div class="grid2" style="margin-top:12px;">
    <div>
      <label>Consent #1: id</label>
      <input type="text" id="c1_id"/>
      <label>label</label>
      <input type="text" id="c1_label"/>
      <label>url</label>
      <input type="text" id="c1_url"/>
    </div>
    <div>
      <label>Consent #2: id</label>
      <input type="text" id="c2_id"/>
      <label>label</label>
      <input type="text" id="c2_label"/>
      <label>url</label>
      <input type="text" id="c2_url"/>
    </div>
  </div>
</div>

<div class="card">
  <h2>Системные тексты</h2>

  <label>session_completed</label>
  <textarea id="t_session_completed"></textarea>

  <label>duplicate_lead</label>
  <textarea id="t_duplicate_lead"></textarea>

  <label>consent_required</label>
  <textarea id="t_consent_required"></textarea>
</div>

<div class="card">
  <h2>Диалоговые тексты (dialogue)</h2>
  <p class="muted">Эти тексты используются в сценариях и консультации. Если поле пустое — будет использовано значение по умолчанию.</p>

  <div class="grid2">
    <div>
      <label>choose_user_type</label>
      <textarea id="d_choose_user_type"></textarea>

      <label>choose_client_type</label>
      <textarea id="d_choose_client_type"></textarea>

      <label>menu_after_choice</label>
      <textarea id="d_menu_after_choice"></textarea>

      <label>press_button</label>
      <textarea id="d_press_button"></textarea>

      <label>ask_question</label>
      <textarea id="d_ask_question"></textarea>

      <label>lead_intro</label>
      <textarea id="d_lead_intro"></textarea>

      <label>already_collecting</label>
      <textarea id="d_already_collecting"></textarea>

      <label>bad_input</label>
      <textarea id="d_bad_input"></textarea>
    </div>

    <div>
      <label>cta_leave_lead</label>
      <textarea id="d_cta_leave_lead"></textarea>

      <label>post_submit_hint</label>
      <textarea id="d_post_submit_hint"></textarea>

      <label>goodbye</label>
      <textarea id="d_goodbye"></textarea>

      <label>cant_withdraw</label>
      <textarea id="d_cant_withdraw"></textarea>

      <label>cant_edit</label>
      <textarea id="d_cant_edit"></textarea>

      <label>new_lead_requires_restart</label>
      <textarea id="d_new_lead_requires_restart"></textarea>
    </div>
  </div>
</div>

<div class="card">
  <h2>LLM Prompts</h2>
  <p class="muted">Можно переопределить системный промпт и правила консультации. Если пусто — используются умолчания из кода.</p>

  <label>prompts.system (system prompt override)</label>
  <textarea id="p_system" placeholder="Оставьте пустым, чтобы использовать системный промпт по умолчанию"></textarea>

  <label>prompts.consult_rules (правила консультации)</label>
  <textarea id="p_consult_rules" placeholder="Оставьте пустым, чтобы использовать consult_rules по умолчанию"></textarea>
</div>

<div class="card">
  <h2>Quick replies</h2>
  <p class="muted">Показываются в UI как кнопки. (JSON)</p>

  <div class="grid2">
    <div>
      <label>user_type (loan/invest)</label>
      <textarea id="qr_user_type" placeholder='[{"id":"loan","title":"Займ"},{"id":"invest","title":"Инвестировать"}]'></textarea>
    </div>
    <div>
      <label>client_type (phys/business)</label>
      <textarea id="qr_client_type" placeholder='[{"id":"phys","title":"Физическое лицо"},{"id":"business","title":"Бизнес"}]'></textarea>
    </div>
  </div>
</div>

<div class="card">
  <h2>Вопросы анкеты (data_collection)</h2>
  <p class="muted">Ключи должны совпадать с REQUIRED_FIELDS.</p>

  <h3>loan_phys</h3>
  <div class="grid2">
    <div><label>name</label><input id="q_lp_name" type="text"/></div>
    <div><label>phone</label><input id="q_lp_phone" type="text"/></div>
    <div><label>amount</label><input id="q_lp_amount" type="text"/></div>
    <div><label>collateral</label><input id="q_lp_collateral" type="text"/></div>
    <div><label>purpose</label><input id="q_lp_purpose" type="text"/></div>
  </div>

  <hr/>

  <h3>loan_business</h3>
  <div class="grid2">
    <div><label>name</label><input id="q_lb_name" type="text"/></div>
    <div><label>phone</label><input id="q_lb_phone" type="text"/></div>
    <div><label>amount</label><input id="q_lb_amount" type="text"/></div>
    <div><label>collateral</label><input id="q_lb_collateral" type="text"/></div>
    <div><label>purpose</label><input id="q_lb_purpose" type="text"/></div>
  </div>

  <hr/>

  <h3>invest</h3>
  <div class="grid2">
    <div><label>name</label><input id="q_inv_name" type="text"/></div>
    <div><label>phone</label><input id="q_inv_phone" type="text"/></div>
    <div><label>amount</label><input id="q_inv_amount" type="text"/></div>
    <div><label>horizon</label><input id="q_inv_horizon" type="text"/></div>
    <div><label>purpose</label><input id="q_inv_purpose" type="text"/></div>
  </div>
</div>

<script>
function byId(id){ return document.getElementById(id); }
function setErr(t){ byId('err').textContent = t || ''; }
function setOk(t){ byId('ok').textContent = t || ''; }
function setStatus(t){ byId('status').textContent = t || ''; }

let content = null;

function safeJsonParse(s, fallback){
  try { return JSON.parse(s); } catch(e){ return fallback; }
}

// ---- defaults ----
const DEFAULTS = {
  disclaimer: {
    text: "Добро пожаловать в финансовый консультант ББК Инвест.",
    consent: {
      button_text: "Продолжить",
      items: [
        {id:"pd", label:"Согласен на обработку персональных данных", url:"https://example.com/consent/pd"},
        {id:"liability", label:"Согласен с ограничением ответственности", url:"https://example.com/consent/liability"},
      ]
    }
  },
  texts: {
    session_completed: "Спасибо! Ваша заявка принята. Наш специалист свяжется с вами в ближайшее время.\n\nМогу ли я ещё чем-нибудь помочь?",
    duplicate_lead: "Похоже, вы уже оставляли заявку недавно. Мы свяжемся с вами в ближайшее время.",
    consent_required: "Чтобы продолжить, пожалуйста, подтвердите согласие."
  },
  quick_replies: {
    user_type: [
      {"id":"loan","title":"Получить займ"},
      {"id":"invest","title":"Инвестировать"}
    ],
    client_type: [
      {"id":"phys","title":"Физическое лицо"},
      {"id":"business","title":"Бизнес"}
    ]
  },
  questions: {
    loan_phys: {
      name: "Как к вам обращаться?",
      phone: "Укажите телефон для связи",
      amount: "На какую сумму вы рассчитываете?",
      collateral: "Какое обеспечение вы готовы предоставить (недвижимость, авто и др.)?",
      purpose: "Какая цель займа?",
    },
    loan_business: {
      name: "Как к вам обращаться?",
      phone: "Укажите телефон для связи",
      amount: "На какую сумму вы рассчитываете?",
      collateral: "Какое обеспечение вы готовы предоставить (недвижимость, авто и др.)?",
      purpose: "Какая цель займа?",
    },
    invest: {
      name: "Как к вам обращаться?",
      phone: "Укажите телефон для связи",
      amount: "Какую сумму вы планируете инвестировать?",
      horizon: "На какой срок планируете инвестировать (в месяцах)?",
      purpose: "Какая цель инвестирования (пассивный доход, сохранение капитала и т.д.)?",
    }
  },
  // NEW: dialogue + prompts
  dialogue: {
    choose_user_type: "Вы рассматриваете получение займа или хотите инвестировать?",
    choose_client_type: "Кто вы: физическое лицо или представитель бизнеса?",
    menu_after_choice: "Принято! Дальше можно оставить заявку на звонок или хотите побольше узнать о продуктах компании?",
    press_button: "Пожалуйста, выберите действие кнопкой ниже.",
    ask_question: "Конечно! Что бы хотели узнать?",
    lead_intro: "Хорошо, давайте оформим заявку.",
    already_collecting: "Мы уже оформляем заявку!",
    bad_input: "Похоже, это не ответ на вопрос.",
    cta_leave_lead: "Если хотите, я могу помочь оформить заявку — нажмите «Оставить заявку».",
    post_submit_hint: "Если у вас есть ещё вопросы — напишите их, либо выберите вариант ниже.",
    goodbye: "Хорошо! Если появятся вопросы — буду рад помочь. Хорошего дня!",
    cant_withdraw: "Понимаю вас. Отозвать или удалить заявку через чат нельзя — она уже передана специалисту.\n\nНо переживать не о чем: заявка ни к чему не обязывает. Если вы передумали, просто сообщите об этом специалисту при звонке — мы не будем вас беспокоить.",
    cant_edit: "Изменить заявку полностью через чат нельзя — она уже передана специалисту.\n\nЕсли вы ошиблись в номере телефона, напишите правильный номер — это действительно важно.",
    new_lead_requires_restart: "Если вы хотите оставить новую заявку после уже отправленной, нужен новый номер телефона и новый диалог. Пожалуйста, начните заново с /chat/start."
  },
  prompts: {
    system: "",
    consult_rules:
      "Пользователь задаёт вопрос.\n" +
      "Если в базе знаний есть прямой ответ — используй его.\n" +
      "Если прямого ответа нет, но вопрос общий про продукты/процесс — дай обобщённый ответ, " +
      "не называя конкретных цифр/условий, которых нет в базе знаний.\n" +
      "Если вопрос требует точных условий/ставок/сроков, которых нет — честно скажи и предложи оставить заявку.\n" +
      "Пиши кратко и по делу."
  }
};

function deepMerge(target, source){
  // source overrides target when source has non-null/defined values
  if(source === null || source === undefined) return target;
  if(Array.isArray(target) && Array.isArray(source)){
    return source.length ? source : target;
  }
  if(typeof target === 'object' && typeof source === 'object' && target && source){
    const out = {...target};
    for(const k of Object.keys(source)){
      if(source[k] === undefined) continue;
      if(out[k] && typeof out[k] === 'object' && typeof source[k] === 'object' && !Array.isArray(out[k]) && !Array.isArray(source[k])){
        out[k] = deepMerge(out[k], source[k]);
      } else if(Array.isArray(out[k]) && Array.isArray(source[k])){
        out[k] = source[k].length ? source[k] : out[k];
      } else {
        out[k] = (source[k] === "" ? "" : source[k]); // keep empty string if user wants "blank"
      }
    }
    return out;
  }
  return source;
}

function ensureDefaults(c){
  c = c || {};
  // NOTE: user payload structure is "content" itself, not wrapper
  // normalize legacy shapes, then merge with DEFAULTS.
  const merged = deepMerge(DEFAULTS, c);

  // legacy compat: some older content used texts.dialogue; now we allow either
  merged.texts = merged.texts || {};
  merged.texts.dialogue = merged.texts.dialogue || {};
  merged.prompts = merged.prompts || {};
  // ensure consent items 2
  merged.disclaimer = merged.disclaimer || {};
  merged.disclaimer.consent = merged.disclaimer.consent || {};
  merged.disclaimer.consent.items = merged.disclaimer.consent.items || [];
  while(merged.disclaimer.consent.items.length < 2){
    merged.disclaimer.consent.items.push({id:'',label:'',url:''});
  }
  // questions
  merged.questions = merged.questions || {};
  merged.questions.loan_phys = merged.questions.loan_phys || {};
  merged.questions.loan_business = merged.questions.loan_business || {};
  merged.questions.invest = merged.questions.invest || {};
  return merged;
}

function getDialogue(c){
  // allow both new location (dialogue) and recommended (texts.dialogue)
  // preferred write-back: texts.dialogue
  const d = ((c.texts || {}).dialogue) || {};
  // if empty but c.dialogue exists, use it as fallback
  if(Object.keys(d).length === 0 && c.dialogue){
    return c.dialogue;
  }
  return d;
}

function fill(){
  const c = ensureDefaults(content);
  const d = getDialogue(c);
  const p = c.prompts || {};

  byId('d_text').value = c.disclaimer.text || DEFAULTS.disclaimer.text;
  byId('d_btn').value = (c.disclaimer.consent.button_text || DEFAULTS.disclaimer.consent.button_text);

  byId('c1_id').value = c.disclaimer.consent.items[0].id || DEFAULTS.disclaimer.consent.items[0].id;
  byId('c1_label').value = c.disclaimer.consent.items[0].label || DEFAULTS.disclaimer.consent.items[0].label;
  byId('c1_url').value = c.disclaimer.consent.items[0].url || DEFAULTS.disclaimer.consent.items[0].url;

  byId('c2_id').value = c.disclaimer.consent.items[1].id || DEFAULTS.disclaimer.consent.items[1].id;
  byId('c2_label').value = c.disclaimer.consent.items[1].label || DEFAULTS.disclaimer.consent.items[1].label;
  byId('c2_url').value = c.disclaimer.consent.items[1].url || DEFAULTS.disclaimer.consent.items[1].url;

  // old system texts
  byId('t_session_completed').value = c.texts.session_completed || DEFAULTS.texts.session_completed;
  byId('t_duplicate_lead').value = c.texts.duplicate_lead || DEFAULTS.texts.duplicate_lead;
  byId('t_consent_required').value = c.texts.consent_required || DEFAULTS.texts.consent_required;

  // NEW dialogue texts (show defaults if empty)
  byId('d_choose_user_type').value = d.choose_user_type || DEFAULTS.dialogue.choose_user_type;
  byId('d_choose_client_type').value = d.choose_client_type || DEFAULTS.dialogue.choose_client_type;
  byId('d_menu_after_choice').value = d.menu_after_choice || DEFAULTS.dialogue.menu_after_choice;
  byId('d_press_button').value = d.press_button || DEFAULTS.dialogue.press_button;
  byId('d_ask_question').value = d.ask_question || DEFAULTS.dialogue.ask_question;
  byId('d_lead_intro').value = d.lead_intro || DEFAULTS.dialogue.lead_intro;
  byId('d_already_collecting').value = d.already_collecting || DEFAULTS.dialogue.already_collecting;
  byId('d_bad_input').value = d.bad_input || DEFAULTS.dialogue.bad_input;
  byId('d_cta_leave_lead').value = d.cta_leave_lead || DEFAULTS.dialogue.cta_leave_lead;
  byId('d_post_submit_hint').value = d.post_submit_hint || DEFAULTS.dialogue.post_submit_hint;
  byId('d_goodbye').value = d.goodbye || DEFAULTS.dialogue.goodbye;
  byId('d_cant_withdraw').value = d.cant_withdraw || DEFAULTS.dialogue.cant_withdraw;
  byId('d_cant_edit').value = d.cant_edit || DEFAULTS.dialogue.cant_edit;
  byId('d_new_lead_requires_restart').value = d.new_lead_requires_restart || DEFAULTS.dialogue.new_lead_requires_restart;

  // NEW prompts (show defaults if empty)
  byId('p_system').value = (p.system !== undefined && p.system !== null && p.system !== "") ? p.system : DEFAULTS.prompts.system;
  byId('p_consult_rules').value = (p.consult_rules !== undefined && p.consult_rules !== null && p.consult_rules !== "") ? p.consult_rules : DEFAULTS.prompts.consult_rules;

  byId('qr_user_type').value = JSON.stringify(c.quick_replies.user_type || DEFAULTS.quick_replies.user_type, null, 2);
  byId('qr_client_type').value = JSON.stringify(c.quick_replies.client_type || DEFAULTS.quick_replies.client_type, null, 2);

  byId('q_lp_name').value = c.questions.loan_phys.name || DEFAULTS.questions.loan_phys.name;
  byId('q_lp_phone').value = c.questions.loan_phys.phone || DEFAULTS.questions.loan_phys.phone;
  byId('q_lp_amount').value = c.questions.loan_phys.amount || DEFAULTS.questions.loan_phys.amount;
  byId('q_lp_collateral').value = c.questions.loan_phys.collateral || DEFAULTS.questions.loan_phys.collateral;
  byId('q_lp_purpose').value = c.questions.loan_phys.purpose || DEFAULTS.questions.loan_phys.purpose;

  byId('q_lb_name').value = c.questions.loan_business.name || DEFAULTS.questions.loan_business.name;
  byId('q_lb_phone').value = c.questions.loan_business.phone || DEFAULTS.questions.loan_business.phone;
  byId('q_lb_amount').value = c.questions.loan_business.amount || DEFAULTS.questions.loan_business.amount;
  byId('q_lb_collateral').value = c.questions.loan_business.collateral || DEFAULTS.questions.loan_business.collateral;
  byId('q_lb_purpose').value = c.questions.loan_business.purpose || DEFAULTS.questions.loan_business.purpose;

  byId('q_inv_name').value = c.questions.invest.name || DEFAULTS.questions.invest.name;
  byId('q_inv_phone').value = c.questions.invest.phone || DEFAULTS.questions.invest.phone;
  byId('q_inv_amount').value = c.questions.invest.amount || DEFAULTS.questions.invest.amount;
  byId('q_inv_horizon').value = c.questions.invest.horizon || DEFAULTS.questions.invest.horizon;
  byId('q_inv_purpose').value = c.questions.invest.purpose || DEFAULTS.questions.invest.purpose;
}

function collect(){
  const c = ensureDefaults(content);

  c.disclaimer.text = byId('d_text').value || DEFAULTS.disclaimer.text;
  c.disclaimer.consent.button_text = byId('d_btn').value || DEFAULTS.disclaimer.consent.button_text;

  c.disclaimer.consent.items[0] = {
    id: byId('c1_id').value || DEFAULTS.disclaimer.consent.items[0].id,
    label: byId('c1_label').value || DEFAULTS.disclaimer.consent.items[0].label,
    url: byId('c1_url').value || DEFAULTS.disclaimer.consent.items[0].url
  };
  c.disclaimer.consent.items[1] = {
    id: byId('c2_id').value || DEFAULTS.disclaimer.consent.items[1].id,
    label: byId('c2_label').value || DEFAULTS.disclaimer.consent.items[1].label,
    url: byId('c2_url').value || DEFAULTS.disclaimer.consent.items[1].url
  };

  // old system texts
  c.texts.session_completed = byId('t_session_completed').value || "";
  c.texts.duplicate_lead = byId('t_duplicate_lead').value || "";
  c.texts.consent_required = byId('t_consent_required').value || "";

  // NEW: store dialogue in texts.dialogue (recommended by backend patch)
  c.texts.dialogue = c.texts.dialogue || {};
  c.texts.dialogue.choose_user_type = byId('d_choose_user_type').value || "";
  c.texts.dialogue.choose_client_type = byId('d_choose_client_type').value || "";
  c.texts.dialogue.menu_after_choice = byId('d_menu_after_choice').value || "";
  c.texts.dialogue.press_button = byId('d_press_button').value || "";
  c.texts.dialogue.ask_question = byId('d_ask_question').value || "";
  c.texts.dialogue.lead_intro = byId('d_lead_intro').value || "";
  c.texts.dialogue.already_collecting = byId('d_already_collecting').value || "";
  c.texts.dialogue.bad_input = byId('d_bad_input').value || "";
  c.texts.dialogue.cta_leave_lead = byId('d_cta_leave_lead').value || "";
  c.texts.dialogue.post_submit_hint = byId('d_post_submit_hint').value || "";
  c.texts.dialogue.goodbye = byId('d_goodbye').value || "";
  c.texts.dialogue.cant_withdraw = byId('d_cant_withdraw').value || "";
  c.texts.dialogue.cant_edit = byId('d_cant_edit').value || "";
  c.texts.dialogue.new_lead_requires_restart = byId('d_new_lead_requires_restart').value || "";

  // NEW prompts
  c.prompts = c.prompts || {};
  c.prompts.system = byId('p_system').value || "";          // empty => backend uses default
  c.prompts.consult_rules = byId('p_consult_rules').value || "";

  c.quick_replies.user_type = safeJsonParse(byId('qr_user_type').value, c.quick_replies.user_type || DEFAULTS.quick_replies.user_type);
  c.quick_replies.client_type = safeJsonParse(byId('qr_client_type').value, c.quick_replies.client_type || DEFAULTS.quick_replies.client_type);

  c.questions.loan_phys = {
    name: byId('q_lp_name').value || "",
    phone: byId('q_lp_phone').value || "",
    amount: byId('q_lp_amount').value || "",
    collateral: byId('q_lp_collateral').value || "",
    purpose: byId('q_lp_purpose').value || "",
  };
  c.questions.loan_business = {
    name: byId('q_lb_name').value || "",
    phone: byId('q_lb_phone').value || "",
    amount: byId('q_lb_amount').value || "",
    collateral: byId('q_lb_collateral').value || "",
    purpose: byId('q_lb_purpose').value || "",
  };
  c.questions.invest = {
    name: byId('q_inv_name').value || "",
    phone: byId('q_inv_phone').value || "",
    amount: byId('q_inv_amount').value || "",
    horizon: byId('q_inv_horizon').value || "",
    purpose: byId('q_inv_purpose').value || "",
  };

  return c;
}

async function load(){
  setErr(''); setOk(''); setStatus('Загружаю...');
  const res = await fetch('/admin/content', {method:'GET'});
  if(!res.ok){
    setStatus('');
    setErr('Не удалось загрузить /admin/content: ' + res.status + ' ' + await res.text());
    return;
  }
  content = await res.json();
  content = ensureDefaults(content);
  fill();
  setStatus('OK');
}

async function save(){
  setErr(''); setOk(''); setStatus('Сохраняю...');
  const payload = collect();

  const res = await fetch('/admin/content', {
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
load();
</script>
"""
