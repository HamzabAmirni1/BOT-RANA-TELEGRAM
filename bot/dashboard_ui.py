"""HTML/CSS/JS frontend for the RANA Web Admin Control Panel."""

DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>RANA Control Panel</title>
  <style>
    :root {
      --bg: #0b1120;
      --surface: #111827;
      --card: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --primary: #3b82f6;
      --primary-hover: #2563eb;
      --success: #10b981;
      --danger: #ef4444;
      --warning: #f59e0b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
    .topbar {
      display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between;
      background: var(--surface); border-bottom: 1px solid var(--border); padding: 14px 22px;
      position: sticky; top: 0; z-index: 20;
    }
    .brand { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 1.2rem; }
    .badge {
      padding: 4px 10px; border-radius: 999px; font-size: 0.78rem; font-weight: 700;
      display: inline-flex; align-items: center; gap: 6px;
    }
    .badge.ok { background: rgba(16,185,129,.18); color: #34d399; border: 1px solid rgba(16,185,129,.4); }
    .badge.warn { background: rgba(245,158,11,.18); color: #fbbf24; border: 1px solid rgba(245,158,11,.4); }
    .badge.err { background: rgba(239,68,68,.18); color: #f87171; border: 1px solid rgba(239,68,68,.4); }
    .tabs {
      display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 20px;
      background: var(--surface); padding: 8px; border-radius: 12px; border: 1px solid var(--border);
    }
    .tab-btn {
      background: transparent; color: var(--muted); border: none; padding: 9px 14px;
      border-radius: 8px; cursor: pointer; font-weight: 600; font-size: 0.92rem;
    }
    .tab-btn.active { background: var(--primary); color: #fff; }
    .tab-panel { display: none; }
    .tab-panel.active { display: block; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 20px; }
    .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px;
      margin-bottom: 16px;
    }
    .kpi-label { color: var(--muted); font-size: 0.85rem; }
    .kpi-val { font-size: 1.7rem; font-weight: 800; margin-top: 4px; }
    h2, h3 { margin-top: 0; }
    .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }
    label { display: block; font-size: 0.86rem; color: var(--muted); margin-bottom: 5px; font-weight: 600; }
    input, select, textarea {
      width: 100%; background: var(--surface); color: var(--text); border: 1px solid var(--border);
      border-radius: 8px; padding: 10px 12px; font-size: 0.95rem; font-family: inherit;
    }
    textarea { min-height: 120px; resize: vertical; }
    .btn {
      background: var(--primary); color: #fff; border: none; padding: 9px 16px;
      border-radius: 8px; cursor: pointer; font-weight: 700; font-size: 0.9rem;
      display: inline-flex; align-items: center; gap: 6px;
    }
    .btn:hover { background: var(--primary-hover); }
    .btn.sec { background: #334155; }
    .btn.ok { background: var(--success); }
    .btn.err { background: var(--danger); }
    .btn.warn { background: var(--warning); color: #111; }
    .btn.sm { padding: 5px 10px; font-size: 0.82rem; }
    .row-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
    th, td { padding: 10px; border-bottom: 1px solid var(--border); text-align: start; }
    th { color: var(--muted); font-weight: 700; }
    .table-wrap { overflow-x: auto; }
    .auth-box {
      max-width: 420px; margin: 70px auto; background: var(--card);
      border: 1px solid var(--border); border-radius: 14px; padding: 26px;
    }
    .toast {
      position: fixed; bottom: 20px; left: 20px; z-index: 50;
      background: #0f172a; border: 1px solid var(--primary); color: #fff;
      padding: 12px 18px; border-radius: 10px; display: none; box-shadow: 0 10px 25px rgba(0,0,0,.4);
    }
    .muted { color: var(--muted); font-size: 0.85rem; }
    .hidden { display: none !important; }
  </style>
</head>
<body>

<div id="auth-screen" class="auth-box hidden">
  <h2 id="auth-title">🔐 تسجيل الدخول للوحة التحكم</h2>
  <p id="auth-desc" class="muted">أدخل كلمة المرور لإدارة البوت بالكامل.</p>
  <form id="auth-form">
    <div style="margin-bottom:14px;">
      <label for="auth-pass">كلمة المرور</label>
      <input id="auth-pass" type="password" required placeholder="••••••••" />
    </div>
    <button class="btn" style="width:100%; justify-content:center;" type="submit" id="auth-submit">دخول</button>
  </form>
</div>

<div id="app-screen" class="hidden">
  <div class="topbar">
    <div class="brand">
      <span>🤖</span>
      <span id="top-store-name">RANA</span>
      <span id="bot-status-badge" class="badge warn">...</span>
      <span id="bot-username" class="muted"></span>
    </div>
    <div class="row-actions">
      <button class="btn sm ok" onclick="restartBot()">🔄 تشغيل / إعادة تشغيل البوت</button>
      <button class="btn sm warn" id="toggle-maint-btn" onclick="toggleMaintenance()">🛠️ وضع الصيانة</button>
      <button class="btn sm sec" onclick="loadAll()">↻ تحديث</button>
      <button class="btn sm err" onclick="logout()">خروج</button>
    </div>
  </div>

  <div class="container">
    <div id="bot-maint-banner" class="card hidden" style="border-color: var(--warning); background: rgba(245,158,11,.14); display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between;">
      <span>🛠️ <strong>تنبيه:</strong> البوت حالياً في <b>وضع الصيانة</b> ولن يرد على المستخدمين (باستثناء الإدمن).</span>
      <button class="btn sm ok" onclick="toggleMaintenance()">▶️ تشغيل البوت للعموم الآن</button>
    </div>
    <div id="bot-error-banner" class="card hidden" style="border-color: var(--danger); background: rgba(239,68,68,.12);">
      <strong>⚠️ تنبيه البوت:</strong> <span id="bot-error-text"></span>
    </div>

    <div class="tabs">
      <button class="tab-btn active" data-tab="overview">📊 النظرة العامة</button>
      <button class="tab-btn" data-tab="settings">⚙️ الإعدادات والنصوص</button>
      <button class="tab-btn" data-tab="services">📱 الخدمات والأسعار</button>
      <button class="tab-btn" data-tab="users">👥 المستخدمون</button>
      <button class="tab-btn" data-tab="deposits">💳 طلبات الشحن</button>
      <button class="tab-btn" data-tab="orders">🧾 الطلبات</button>
      <button class="tab-btn" data-tab="broadcast">📢 إذاعة جماعية</button>
    </div>

    <!-- OVERVIEW -->
    <div id="tab-overview" class="tab-panel active">
      <div class="grid">
        <div class="card"><div class="kpi-label">إجمالي المستخدمين</div><div class="kpi-val" id="kpi-users">0</div></div>
        <div class="card"><div class="kpi-label">مجموع أرصدة المستخدمين</div><div class="kpi-val" id="kpi-balances">0</div></div>
        <div class="card"><div class="kpi-label">إجمالي الطلبات</div><div class="kpi-val" id="kpi-orders">0</div></div>
        <div class="card"><div class="kpi-label">الأكواد المستلمة</div><div class="kpi-val" id="kpi-completed">0</div></div>
        <div class="card"><div class="kpi-label">إجمالي المداخيل</div><div class="kpi-val" id="kpi-revenue">0</div></div>
        <div class="card"><div class="kpi-label">طلبات الشحن المعلقة</div><div class="kpi-val" id="kpi-pending-deps">0</div></div>
        <div class="card"><div class="kpi-label">رصيد المزود (API)</div><div class="kpi-val" id="kpi-provider-bal">-</div></div>
      </div>
      <div class="card">
        <h3>🚀 كيف تربط البوت وتتحكم فيه؟</h3>
        <p class="muted">
          من تبويب <b>الإعدادات والنصوص</b> تقدر تغيّر اسم المتجر (<b>RANA</b>)، توكن البوت من <code>@BotFather</code>،
          المزود (<code>demo</code> / <code>5sim</code> / <code>sms_activate</code>)، هامش الربح، العملة، ونص إخلاء المسؤولية قبل الشراء — أي تعديل كيتطبق مباشرة!
        </p>
      </div>
    </div>

    <!-- SETTINGS -->
    <div id="tab-settings" class="tab-panel">
      <form id="settings-form">
        <div class="card">
          <h3>🏷️ الهوية والاتصال بتيليجرام</h3>
          <div class="form-grid">
            <div><label>اسم المتجر / البوت</label><input name="store_name" id="f-store_name" /></div>
            <div><label>معرّف الدعم (بدون @)</label><input name="support_username" id="f-support_username" /></div>
            <div><label>توكن البوت (BOT_TOKEN)</label><input name="bot_token" id="f-bot_token" placeholder="123456:ABC..." /></div>
            <div><label>آيدي الإدمنز (مفصولة بفاصلة)</label><input name="admin_ids" id="f-admin_ids" placeholder="123456789,987654321" /></div>
            <div><label>العملة</label><input name="currency_symbol" id="f-currency_symbol" /></div>
            <div>
              <label>اللغة الافتراضية</label>
              <select name="default_lang" id="f-default_lang">
                <option value="ar">العربية (ar)</option>
                <option value="en">English (en)</option>
                <option value="fr">Français (fr)</option>
              </select>
            </div>
          </div>
        </div>

        <div class="card">
          <h3>🌐 مزود الأرقام والتسعير</h3>
          <div class="form-grid">
            <div>
              <label>المزود (SMS Provider)</label>
              <select name="sms_provider" id="f-sms_provider">
                <option value="demo">demo (تجريبي مجاني)</option>
                <option value="5sim">5sim.net</option>
                <option value="sms_activate">sms_activate (أو شبيه)</option>
              </select>
            </div>
            <div><label>مفتاح API (SMS_API_KEY)</label><input name="sms_api_key" id="f-sms_api_key" /></div>
            <div><label>رابط API مخصص (اختياري لـ SMS-Activate)</label><input name="sms_api_base_url" id="f-sms_api_base_url" /></div>
            <div><label>نسبة الربح المضافة (%)</label><input name="price_markup_percent" id="f-price_markup_percent" type="number" step="0.1" /></div>
          </div>
        </div>

        <div class="card">
          <h3>📝 النصوص والرسائل</h3>
          <div style="margin-bottom:14px;">
            <label>رسالة تأكيد الشراء وإخلاء المسؤولية (تظهر بعد السعر والدولة)</label>
            <textarea name="confirm_instructions" id="f-confirm_instructions"></textarea>
          </div>
          <div style="margin-bottom:14px;">
            <label>معلومات الدفع والشحن (تظهر للمستخدم في قسم المحفظة)</label>
            <textarea name="payment_info" id="f-payment_info" style="min-height:80px;"></textarea>
          </div>
          <div style="margin-bottom:14px;">
            <label>رسالة ترحيب مخصصة (اتركها فارغة لاستعمال الترحيب الافتراضي باسم RANA؛ متغيرات متاحة: {name} {store_name} {balance} {currency} {provider})</label>
            <textarea name="welcome_custom" id="f-welcome_custom" style="min-height:80px;"></textarea>
          </div>
          <button class="btn ok" type="submit">💾 حفظ الإعدادات وإعادة تطبيقها</button>
        </div>
      </form>

      <div class="card">
        <h3>🔑 تغيير كلمة مرور لوحة التحكم</h3>
        <div class="row-actions">
          <input id="new-dash-pass" type="password" placeholder="كلمة المرور الجديدة" style="max-width:280px;" />
          <button class="btn sec" onclick="changePassword()">تحديث كلمة المرور</button>
        </div>
      </div>
    </div>

    <!-- SERVICES -->
    <div id="tab-services" class="tab-panel">
      <div class="card">
        <h3>➕ إضافة خدمة جديدة مخصصة</h3>
        <form id="add-service-form" class="form-grid">
          <div><label>الكود (مثال: shein)</label><input id="ns-code" required /></div>
          <div><label>الاسم المعروض</label><input id="ns-name" required /></div>
          <div><label>الإيموجي</label><input id="ns-emoji" value="📱" /></div>
          <div><label>كود 5sim</label><input id="ns-5sim" placeholder="نفس الكود إن ترك فارغاً" /></div>
          <div><label>كود SMS-Activate</label><input id="ns-sa" placeholder="مثال: ot" /></div>
          <div style="display:flex; align-items:end;"><button class="btn ok" type="submit">➕ إضافة الخدمة</button></div>
        </form>
      </div>

      <div class="card">
        <h3>📋 قائمة الخدمات (تعديل الاسم، الإيموجي، السعر الثابت، أو الإيقاف)</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>الكود</th>
                <th>الإيموجي</th>
                <th>الاسم</th>
                <th>سعر ثابت (0 = تلقائي)</th>
                <th>الحالة</th>
                <th>إجراءات</th>
              </tr>
            </thead>
            <tbody id="services-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- USERS -->
    <div id="tab-users" class="tab-panel">
      <div class="card">
        <div class="row-actions" style="justify-content:space-between; margin-bottom:12px;">
          <h3 style="margin:0;">👥 إدارة المستخدمين</h3>
          <div class="row-actions">
            <input id="user-search" placeholder="بحث بالآيدي أو الاسم..." style="width:240px;" />
            <button class="btn sm" onclick="loadUsers()">🔍 بحث</button>
          </div>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>ID</th><th>الاسم</th><th>اليوزر</th><th>الرصيد</th><th>المصروف</th><th>الحالة</th><th>تحكم</th></tr>
            </thead>
            <tbody id="users-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- DEPOSITS -->
    <div id="tab-deposits" class="tab-panel">
      <div class="card">
        <h3>💳 طلبات شحن الرصيد</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>#</th><th>المستخدم</th><th>المبلغ</th><th>الإثبات</th><th>الحالة</th><th>التاريخ</th><th>إجراء</th></tr>
            </thead>
            <tbody id="deposits-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- ORDERS -->
    <div id="tab-orders" class="tab-panel">
      <div class="card">
        <h3>🧾 آخر طلبات الأرقام</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>#</th><th>المستخدم</th><th>الخدمة</th><th>الدولة</th><th>الرقم</th><th>السعر</th><th>الكود</th><th>الحالة</th></tr>
            </thead>
            <tbody id="orders-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- BROADCAST -->
    <div id="tab-broadcast" class="tab-panel">
      <div class="card">
        <h3>📢 إرسال رسالة لجميع المستخدمين</h3>
        <textarea id="bc-text" placeholder="اكتب الرسالة هنا (يدعم HTML مثل <b>نص</b>)..."></textarea>
        <div style="margin-top:12px;">
          <button class="btn ok" onclick="sendBroadcast()">🚀 إرسال الآن</button>
        </div>
      </div>
    </div>
  </div>
</div>

<div id="toast" class="toast"></div>

<script>
const toast = (msg) => {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.style.display = 'block';
  setTimeout(() => { el.style.display = 'none'; }, 3200);
};

let adminToken = sessionStorage.getItem('rana_admin_token') || '';

async function api(url, opts = {}) {
  const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
  if (adminToken) headers['X-Admin-Token'] = adminToken;
  const res = await fetch(url, {
    credentials: 'same-origin',
    ...opts,
    headers,
  });
  if (res.status === 401) {
    adminToken = '';
    sessionStorage.removeItem('rana_admin_token');
    showAuth(false);
    throw new Error('Unauthorized');
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || 'Request failed');
  return data;
}

function showAuth(isSetup) {
  document.getElementById('app-screen').classList.add('hidden');
  document.getElementById('auth-screen').classList.remove('hidden');
  document.getElementById('auth-title').textContent = isSetup
    ? '🛡️ إعداد كلمة مرور لوحة التحكم لأول مرة'
    : '🔐 تسجيل الدخول للوحة التحكم';
  document.getElementById('auth-desc').textContent = isSetup
    ? 'أنشئ كلمة مرور قوية لحماية موقع التحكم في البوت.'
    : 'أدخل كلمة المرور لإدارة البوت بالكامل.';
  document.getElementById('auth-submit').textContent = isSetup ? 'حفظ والدخول' : 'دخول';
  document.getElementById('auth-form').dataset.mode = isSetup ? 'setup' : 'login';
}

function showApp() {
  document.getElementById('auth-screen').classList.add('hidden');
  document.getElementById('app-screen').classList.remove('hidden');
}

document.getElementById('auth-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const mode = e.target.dataset.mode || 'login';
  const password = document.getElementById('auth-pass').value;
  try {
    const res = await api(mode === 'setup' ? '/api/setup-password' : '/api/login', {
      method: 'POST',
      body: JSON.stringify({ password }),
    });
    if (res.token) {
      adminToken = res.token;
      sessionStorage.setItem('rana_admin_token', adminToken);
    }
    document.getElementById('auth-pass').value = '';
    showApp();
    await loadAll();
  } catch (err) {
    toast('❌ ' + err.message);
  }
});

async function logout() {
  await api('/api/logout', { method: 'POST' });
  adminToken = '';
  sessionStorage.removeItem('rana_admin_token');
  showAuth(false);
}

document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
  });
});

let currentSettings = {};

async function loadAll() {
  try {
    const ov = await api('/api/overview');
    document.getElementById('top-store-name').textContent = ov.store_name;
    document.title = ov.store_name + ' - Control Panel';

    const badge = document.getElementById('bot-status-badge');
    badge.className = 'badge ' + (ov.bot_status === 'running' ? 'ok' : (ov.bot_status === 'no_token' ? 'warn' : 'err'));
    badge.textContent = ov.bot_status.toUpperCase() + (ov.bot_enabled ? '' : ' (MAINTENANCE)');
    document.getElementById('bot-username').textContent = ov.bot_username ? '@' + ov.bot_username : '';

    const maintBtn = document.getElementById('toggle-maint-btn');
    maintBtn.textContent = ov.bot_enabled ? '⏸️ وضع الصيانة (إيقاف للعموم)' : '▶️ تشغيل البوت للعموم';
    maintBtn.className = ov.bot_enabled ? 'btn sm sec' : 'btn sm ok';
    const maintBanner = document.getElementById('bot-maint-banner');
    if (ov.bot_enabled) {
      maintBanner.classList.add('hidden');
    } else {
      maintBanner.classList.remove('hidden');
    }

    const errBanner = document.getElementById('bot-error-banner');
    if (ov.bot_error) {
      errBanner.classList.remove('hidden');
      document.getElementById('bot-error-text').textContent = ov.bot_error;
    } else {
      errBanner.classList.add('hidden');
    }

    const cur = ov.currency_symbol || '$';
    document.getElementById('kpi-users').textContent = ov.stats.users;
    document.getElementById('kpi-balances').textContent = Number(ov.stats.total_user_balances).toFixed(2) + ' ' + cur;
    document.getElementById('kpi-orders').textContent = ov.stats.total_orders;
    document.getElementById('kpi-completed').textContent = ov.stats.completed_orders;
    document.getElementById('kpi-revenue').textContent = Number(ov.stats.revenue).toFixed(2) + ' ' + cur;
    document.getElementById('kpi-pending-deps').textContent = ov.stats.pending_deposits;
    document.getElementById('kpi-provider-bal').textContent = ov.provider_balance !== null ? Number(ov.provider_balance).toFixed(2) : '-';

    await Promise.all([loadSettings(), loadServices(), loadUsers(), loadDeposits(), loadOrders()]);
  } catch (err) {
    if (err.message !== 'Unauthorized') toast('❌ ' + err.message);
  }
}

async function loadSettings() {
  const s = await api('/api/settings');
  currentSettings = s;
  for (const key of ['store_name','support_username','bot_token','admin_ids','currency_symbol','default_lang','sms_provider','sms_api_key','sms_api_base_url','price_markup_percent','confirm_instructions','payment_info','welcome_custom']) {
    const el = document.getElementById('f-' + key);
    if (el) el.value = s[key] ?? '';
  }
}

document.getElementById('settings-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = Object.fromEntries(fd.entries());
  try {
    await api('/api/settings', { method: 'POST', body: JSON.stringify(payload) });
    toast('✅ تم حفظ الإعدادات وتطبيقها بنجاح!');
    await loadAll();
  } catch (err) {
    toast('❌ ' + err.message);
  }
});

async function restartBot() {
  try {
    await api('/api/bot/restart', { method: 'POST' });
    toast('🔄 تم إعادة تشغيل البوت');
    await loadAll();
  } catch (err) {
    toast('❌ ' + err.message);
  }
}

async function toggleMaintenance() {
  try {
    const next = !(currentSettings.bot_enabled ?? true);
    await api('/api/settings', { method: 'POST', body: JSON.stringify({ bot_enabled: next }) });
    toast(next ? '✅ تم تشغيل البوت للعموم' : '🛠️ تم تفعيل وضع الصيانة');
    await loadAll();
  } catch (err) {
    toast('❌ ' + err.message);
  }
}

async function changePassword() {
  const password = document.getElementById('new-dash-pass').value;
  if (!password || password.length < 4) return toast('❌ كلمة المرور قصيرة جداً');
  try {
    await api('/api/change-password', { method: 'POST', body: JSON.stringify({ password }) });
    document.getElementById('new-dash-pass').value = '';
    toast('✅ تم تحديث كلمة المرور');
  } catch (err) {
    toast('❌ ' + err.message);
  }
}

async function loadServices() {
  const data = await api('/api/services');
  const tbody = document.getElementById('services-tbody');
  tbody.innerHTML = '';
  data.services.forEach(svc => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><code>${svc.code}</code> ${svc.is_custom ? '<span class="badge ok">مخصص</span>' : ''}</td>
      <td><input style="width:65px" value="${esc(svc.emoji)}" id="se-${svc.code}" /></td>
      <td><input value="${esc(svc.name)}" id="sn-${svc.code}" /></td>
      <td><input type="number" step="0.001" style="width:110px" value="${svc.fixed_price || 0}" id="sp-${svc.code}" /></td>
      <td><input type="checkbox" style="width:auto" ${svc.enabled ? 'checked' : ''} id="sb-${svc.code}" /></td>
      <td class="row-actions">
        <button class="btn sm ok" onclick="saveService('${svc.code}')">حفظ</button>
        ${svc.is_custom ? `<button class="btn sm err" onclick="deleteService('${svc.code}')">حذف</button>` : ''}
      </td>
    `;
    tbody.appendChild(tr);
  });
}

async function saveService(code) {
  try {
    await api('/api/services/update', {
      method: 'POST',
      body: JSON.stringify({
        code,
        emoji: document.getElementById('se-' + code).value,
        name: document.getElementById('sn-' + code).value,
        fixed_price: parseFloat(document.getElementById('sp-' + code).value || '0'),
        enabled: document.getElementById('sb-' + code).checked,
      }),
    });
    toast('✅ تم حفظ الخدمة ' + code);
    await loadServices();
  } catch (err) { toast('❌ ' + err.message); }
}

async function deleteService(code) {
  try {
    await api('/api/services/delete', { method: 'POST', body: JSON.stringify({ code }) });
    toast('🗑️ تم حذف الخدمة');
    await loadServices();
  } catch (err) { toast('❌ ' + err.message); }
}

document.getElementById('add-service-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  try {
    await api('/api/services/add', {
      method: 'POST',
      body: JSON.stringify({
        code: document.getElementById('ns-code').value.trim(),
        name: document.getElementById('ns-name').value.trim(),
        emoji: document.getElementById('ns-emoji').value.trim() || '📱',
        fivesim_code: document.getElementById('ns-5sim').value.trim(),
        sms_activate_code: document.getElementById('ns-sa').value.trim(),
      }),
    });
    e.target.reset();
    document.getElementById('ns-emoji').value = '📱';
    toast('✅ تمت إضافة الخدمة');
    await loadServices();
  } catch (err) { toast('❌ ' + err.message); }
});

async function loadUsers() {
  const q = document.getElementById('user-search').value || '';
  const data = await api('/api/users?q=' + encodeURIComponent(q));
  const tbody = document.getElementById('users-tbody');
  tbody.innerHTML = '';
  data.users.forEach(u => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><code>${u.user_id}</code></td>
      <td>${esc(u.full_name)}</td>
      <td>${u.username ? '@' + esc(u.username) : '-'}</td>
      <td><b>${Number(u.balance).toFixed(3)}</b></td>
      <td>${Number(u.total_spent).toFixed(3)}</td>
      <td>${u.is_banned ? '<span class="badge err">محظور</span>' : '<span class="badge ok">نشط</span>'}</td>
      <td class="row-actions">
        <button class="btn sm ok" onclick="adjustUser(${u.user_id})">💰 تعديل رصيد</button>
        <button class="btn sm ${u.is_banned ? 'warn' : 'err'}" onclick="toggleBan(${u.user_id}, ${!u.is_banned})">${u.is_banned ? 'فك الحظر' : 'حظر'}</button>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

async function adjustUser(uid) {
  const raw = prompt('أدخل المبلغ للإضافة (مثال: 10) أو الخصم (مثال: -5):');
  if (raw === null) return;
  const delta = parseFloat(raw);
  if (isNaN(delta)) return toast('❌ رقم غير صالح');
  try {
    await api('/api/users/balance', { method: 'POST', body: JSON.stringify({ user_id: uid, delta }) });
    toast('✅ تم تعديل الرصيد');
    await loadUsers();
  } catch (err) { toast('❌ ' + err.message); }
}

async function toggleBan(uid, banned) {
  try {
    await api('/api/users/ban', { method: 'POST', body: JSON.stringify({ user_id: uid, banned }) });
    toast(banned ? '🚫 تم حظر المستخدم' : '✅ تم فك الحظر');
    await loadUsers();
  } catch (err) { toast('❌ ' + err.message); }
}

async function loadDeposits() {
  const data = await api('/api/deposits');
  const tbody = document.getElementById('deposits-tbody');
  tbody.innerHTML = '';
  data.deposits.forEach(d => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>#${d.id}</td>
      <td><code>${d.user_id}</code></td>
      <td><b>${Number(d.amount).toFixed(3)}</b></td>
      <td>${esc(d.proof_text || (d.proof_file_id ? '[صورة مرسلة بالبوت]' : '-'))}</td>
      <td>${d.status}</td>
      <td class="muted">${d.created_at}</td>
      <td class="row-actions">
        ${d.status === 'pending' ? `
          <button class="btn sm ok" onclick="resolveDep(${d.id}, true)">✅ قبول</button>
          <button class="btn sm err" onclick="resolveDep(${d.id}, false)">❌ رفض</button>
        ` : '-'}
      </td>
    `;
    tbody.appendChild(tr);
  });
}

async function resolveDep(id, approve) {
  try {
    await api('/api/deposits/resolve', { method: 'POST', body: JSON.stringify({ deposit_id: id, approve }) });
    toast(approve ? '✅ تم قبول الشحن وإضافته' : '❌ تم رفض الطلب');
    await loadAll();
  } catch (err) { toast('❌ ' + err.message); }
}

async function loadOrders() {
  const data = await api('/api/orders');
  const tbody = document.getElementById('orders-tbody');
  tbody.innerHTML = '';
  data.orders.forEach(o => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>#${o.id}</td>
      <td><code>${o.user_id}</code></td>
      <td>${esc(o.service_name)}</td>
      <td>${esc(o.country_name)}</td>
      <td><code>${esc(o.phone_number)}</code></td>
      <td>${Number(o.price).toFixed(3)}</td>
      <td><code>${esc(o.sms_code || '-')}</code></td>
      <td>${o.status}</td>
    `;
    tbody.appendChild(tr);
  });
}

async function sendBroadcast() {
  const text = document.getElementById('bc-text').value.trim();
  if (!text) return toast('❌ اكتب رسالة أولاً');
  try {
    const res = await api('/api/broadcast', { method: 'POST', body: JSON.stringify({ text }) });
    document.getElementById('bc-text').value = '';
    toast(`📢 تم الإرسال: ${res.sent} نجاح / ${res.failed} فشل`);
  } catch (err) { toast('❌ ' + err.message); }
}

function esc(str) {
  return String(str ?? '').replace(/[&<>"']/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
}

(async function init() {
  const headers = adminToken ? { 'X-Admin-Token': adminToken } : {};
  const status = await fetch('/api/auth-status', { credentials: 'same-origin', headers }).then(r => r.json());
  if (!status.has_password) {
    showAuth(true);
  } else if (!status.authenticated) {
    showAuth(false);
  } else {
    showApp();
    await loadAll();
  }
})();
</script>
</body>
</html>
"""
