const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

/* ========== BACKGROUND PARTICLE (LIQUID FLOW) ========== */
(function particles() {
  const canvas = $('#bg-canvas');
  if (!canvas) return; // Không có canvas thì bỏ qua
  
  // Tạo canvas động nếu chưa có
  const c = document.createElement('canvas');
  c.id = 'bg-canvas';
  c.style.position = 'fixed';
  c.style.inset = '0';
  c.style.zIndex = '0';
  c.style.pointerEvents = 'none';
  document.body.prepend(c);

  const ctx = c.getContext('2d');
  let W, H;
  const particles = [];
  
  function resize() {
    W = c.width = window.innerWidth;
    H = c.height = window.innerHeight;
  }
  window.addEventListener('resize', resize);
  resize();

  for (let i = 0; i < 40; i++) {
    particles.push({
      x: Math.random() * W,
      y: Math.random() * H,
      r: Math.random() * 3 + 1,
      vx: (Math.random() - 0.5) * 0.5,
      vy: (Math.random() - 0.5) * 0.5,
      alpha: Math.random() * 0.5 + 0.1,
    });
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);
    for (let p of particles) {
      p.x += p.vx;
      p.y += p.vy;
      if (p.x < 0 || p.x > W) p.vx *= -1;
      if (p.y < 0 || p.y > H) p.vy *= -1;

      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(0, 229, 255, ${p.alpha})`;
      ctx.shadowBlur = 10;
      ctx.shadowColor = 'rgba(0, 229, 255, 0.5)';
      ctx.fill();
      ctx.shadowBlur = 0;
    }
    requestAnimationFrame(draw);
  }
  draw();
})();

/* ========== TOAST ========== */
function toast(msg, type = 'info', ms = 3200) {
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  const ic = { success: '✓', error: '✗', warn: '⚠', info: 'ℹ' }[type] || '';
  el.textContent = `${ic} ${msg}`;
  $('#toasts').appendChild(el);
  setTimeout(() => { el.style.opacity = '0'; setTimeout(() => el.remove(), 300); }, ms);
}

/* ========== API ========== */
async function api(url, body) {
  try {
    const r = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body || {})
    });
    return await r.json();
  } catch (e) { return { ok: false, error: String(e) }; }
}

/* ========== SCREEN ROUTING ========== */
function showScreen(id) {
  $$('.screen').forEach(s => s.classList.remove('active'));
  $('#' + id).classList.add('active');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

/* ========== STATE ========== */
let currentMode = null;
let currentStep = 1;
let selectedGroups = { ids: [], names: {} };

const MODE_CONFIG = {
  treongon: { title: '📝 TREO NGÔN', content: 'treongon' },
  nhay:     { title: '✨ NHÂY THƯỜNG', content: 'nhay' },
  nhaymau:  { title: '🌈 NHÂY MÀU', content: 'nhay' },
};

/* ========== OPEN TOOL ========== */
function openTool(mode) {
  if (mode === 'tasks') { openTasks(); return; }
  currentMode = mode;
  currentStep = 1;
  selectedGroups = { ids: [], names: {} };

  $('#formTitle').textContent = MODE_CONFIG[mode].title;

  $$('.mode-content').forEach(el => el.style.display = 'none');
  $('#content_' + MODE_CONFIG[mode].content).style.display = 'block';

  $('#f_imei').value = '';
  $('#f_cookie').value = '';
  $('#groupsWrap').innerHTML = '';
  $('#step2Next').disabled = true;

  goToStep(1);
  showScreen('screen-form');
}

function goToStep(n) {
  currentStep = n;
  $$('.step-panel').forEach(p => p.classList.toggle('active', +p.dataset.step === n));
  $$('.step-node').forEach(s => {
    const k = +s.dataset.step;
    s.classList.toggle('active', k === n);
    s.classList.toggle('done', k < n);
  });
  if (n === 4) renderSummary();
}

function renderSummary() {
  const box = $('#summaryBox');
  const imei = $('#f_imei').value.trim();
  const cookie = $('#f_cookie').value.trim();
  const rows = [
    ['Hệ thống', MODE_CONFIG[currentMode].title],
    ['IMEI', imei ? imei.slice(0, 12) + '...' : '(trống)'],
    ['Cookie', cookie ? '✓ Đã nhập' : '(trống)'],
    ['Số nhóm', selectedGroups.ids.length],
    ['Delay', $('#f_delay').value + ' giây'],
  ];
  if (currentMode === 'treongon') {
    const text = $('#f_text').value.trim();
    rows.push(['Nội dung', text ? text.split('\n').length + ' dòng' : '(trống)']);
    rows.push(['Font size', $('#f_font').value]);
    rows.push(['Chế độ màu', $('#f_color').value === 'y' ? 'Mỗi dòng 1 màu' : 'Cả tin 1 màu']);
    const ttl = parseInt($('#f_ttl').value) || 0;
    if (ttl > 0) rows.push(['TTL', ttl + ' giây']);
  } else {
    rows.push(['File', $('#f_file').value || '(trống)']);
    rows.push(['Label', $('#f_label').value]);
    rows.push(['Tag', $('#f_target').value === 'all' ? '@All' : 'Thành viên']);
  }
  
  box.innerHTML = rows.map(([k, v], i) =>
    `<div class="summary-row"><span class="k">${k}</span><span class="v ${i===0?'highlight':''}">${v}</span></div>`
  ).join('');
}

/* ========== STEP 1 ========== */
$('#step1Next').addEventListener('click', () => {
  if (!$('#f_imei').value.trim()) return toast('Vui lòng nhập IMEI!', 'warn');
  if (!$('#f_cookie').value.trim()) return toast('Vui lòng nhập Cookie!', 'warn');
  try { JSON.parse($('#f_cookie').value); }
  catch { return toast('Cookie phải là JSON hợp lệ!', 'error'); }
  goToStep(2);
});

/* ========== STEP 2 ========== */
$('#fetchGroupsBtn').addEventListener('click', async (e) => {
  const btn = e.currentTarget;
  btn.disabled = true; btn.textContent = '⏳ ĐANG QUÉT...';
  const res = await api('/api/fetch-groups', {
    imei: $('#f_imei').value.trim(),
    cookie: $('#f_cookie').value.trim(),
  });
  btn.disabled = false; btn.textContent = '📡 QUÉT LẠI DANH SÁCH';

  if (!res.ok) return toast('Lỗi: ' + res.error, 'error');
  if (!res.groups.length) return toast('Không tìm thấy nhóm nào', 'warn');

  renderGroups(res.groups);
  toast(`Đã tải ${res.groups.length} nhóm`, 'success');
});

function renderGroups(groups) {
  const wrap = $('#groupsWrap');
  wrap.innerHTML = '';

  const head = document.createElement('div');
  head.className = 'groups-header';
  head.innerHTML = `
    <span>${groups.length} mục tiêu</span>
    <span>
      <button data-act="all">CHỌN HẾT</button>
      <button data-act="none">BỎ CHỌN</button>
    </span>`;
  wrap.appendChild(head);

  const list = document.createElement('div');
  list.className = 'groups-list';

  groups.forEach(g => {
    const label = document.createElement('label');
    label.className = 'group-item';
    label.innerHTML = `<input type="checkbox" value="${g.id}" data-name="${g.name}"><span>${g.name}</span>`;
    const cb = label.querySelector('input');
    cb.addEventListener('change', () => {
      label.classList.toggle('checked', cb.checked);
      updateSelected();
    });
    list.appendChild(label);
  });
  wrap.appendChild(list);

  head.querySelector('[data-act="all"]').onclick = () => {
    list.querySelectorAll('input').forEach(c => {
      c.checked = true;
      c.closest('.group-item').classList.add('checked');
    });
    updateSelected();
  };
  head.querySelector('[data-act="none"]').onclick = () => {
    list.querySelectorAll('input').forEach(c => {
      c.checked = false;
      c.closest('.group-item').classList.remove('checked');
    });
    updateSelected();
  };
}

function updateSelected() {
  selectedGroups = { ids: [], names: {} };
  $$('#groupsWrap input[type=checkbox]:checked').forEach(c => {
    selectedGroups.ids.push(c.value);
    selectedGroups.names[c.value] = c.dataset.name;
  });
  $('#step2Next').disabled = selectedGroups.ids.length === 0;
}

$('#step2Back').addEventListener('click', () => goToStep(1));
$('#step2Next').addEventListener('click', () => goToStep(3));

/* ========== STEP 3 ========== */
$('#step3Back').addEventListener('click', () => goToStep(2));
$('#step3Next').addEventListener('click', () => {
  if (currentMode === 'treongon' && !$('#f_text').value.trim()) {
    return toast('Vui lòng nhập nội dung!', 'warn');
  }
  if (currentMode !== 'treongon' && !$('#f_file').value.trim()) {
    return toast('Vui lòng nhập tên file!', 'warn');
  }
  goToStep(4);
});

/* ========== STEP 4 ========== */
$('#step4Back').addEventListener('click', () => goToStep(3));
$('#startBtn').addEventListener('click', async (e) => {
  const btn = e.currentTarget;
  btn.disabled = true; btn.textContent = '⏳ ĐANG KHỞI TẠO...';

  let res;
  if (currentMode === 'treongon') {
    const ttl = parseInt($('#f_ttl').value) || 0;
    res = await api('/api/treongon/start', {
      imei: $('#f_imei').value.trim(),
      cookie: $('#f_cookie').value.trim(),
      message_text: $('#f_text').value,
      delay: parseFloat($('#f_delay').value) || 5,
      ttl: ttl > 0 ? ttl : null,
      font_size: parseInt($('#f_font').value) || 40,
      color_mode: $('#f_color').value,
      group_ids: selectedGroups.ids,
      group_names: selectedGroups.names,
    });
  } else {
    const colored = currentMode === 'nhaymau';
    res = await api('/api/nhay/start', {
      imei: $('#f_imei').value.trim(),
      cookie: $('#f_cookie').value.trim(),
      filename: $('#f_file').value.trim(),
      delay: parseFloat($('#f_delay').value) || 5,
      label: $('#f_label').value.trim() || 'Acc',
      colored,
      users: $('#f_target').value === 'all' ? ['@all'] : null,
      group_ids: selectedGroups.ids,
      group_names: selectedGroups.names,
    });
  }

  btn.disabled = false; btn.textContent = '🔥 BẮT ĐẦU';
  if (!res.ok) return toast('Lỗi: ' + res.error, 'error');
  toast(`Đã kích hoạt ${res.started.length} tiến trình!`, 'success');
  setTimeout(() => showScreen('screen-home'), 800);
});

/* ========== BACK ========== */
$('#backBtn').addEventListener('click', () => showScreen('screen-home'));
$('#backFromTasks').addEventListener('click', () => showScreen('screen-home'));

/* ========== TASKS ========== */
function openTasks() {
  showScreen('screen-tasks');
  refreshTasks();
}
$('#openTasksBtn').addEventListener('click', openTasks);

async function refreshTasks() {
  let tasks = [];
  try { tasks = await (await fetch('/api/tasks')).json(); } catch {}
  $('#taskCount').textContent = tasks.length;
  const box = $('#taskList');
  box.innerHTML = '';
  if (!tasks.length) return;

  tasks.forEach(t => {
    const cls = (t.info.type || '').includes('Màu') ? 'mau'
      : (t.info.type || '').includes('Treo') ? 'treo' : 'nhay';
    const el = document.createElement('div');
    el.className = 'task-item';
    el.innerHTML = `
      <div class="id">#${t.id}</div>
      <div class="name" title="${t.info.name || ''}">${t.info.name || ''}</div>
      <div class="type ${cls}">${t.info.type || ''}</div>
      <button data-id="${t.id}">DỪNG</button>`;
    el.querySelector('button').onclick = async (ev) => {
      ev.currentTarget.disabled = true;
      ev.currentTarget.textContent = '...';
      await api('/api/stop/' + t.id);
      toast(`Đã hủy tiến trình #${t.id}`, 'success');
      refreshTasks();
    };
    box.appendChild(el);
  });
}

$('#stopAll').addEventListener('click', async () => {
  if (!confirm('Hủy toàn bộ tiến trình đang chạy?')) return;
  await api('/api/stop-all');
  toast('Đã hủy toàn bộ tiến trình', 'success');
  refreshTasks();
});

/* ========== LOGS ========== */
let lastLen = 0;
async function pollLogs() {
  try {
    const logs = await (await fetch('/api/logs')).json();
    if (logs.length !== lastLen) {
      const box = $('#logBox');
      const bottom = box.scrollHeight - box.scrollTop - box.clientHeight < 80;
      box.textContent = logs.join('\n');
      if (bottom) box.scrollTop = box.scrollHeight;
      lastLen = logs.length;
    }
  } catch {}
  setTimeout(pollLogs, 2000);
}

/* ========== INIT ========== */
$$('.glass-card').forEach(card => {
  card.addEventListener('click', () => openTool(card.dataset.open));
});

setInterval(() => {
  if ($('#screen-home').classList.contains('active') ||
      $('#screen-tasks').classList.contains('active')) {
    refreshTasks();
  }
}, 3000);

refreshTasks();
pollLogs();