/* =========================================================
   Muzira Online Courses — student dashboard (live data)
   Rendering follows the prototype. Data comes from the server
   (#mz-state) and every change is saved through the JSON API.
   ========================================================= */
(function () {
  'use strict';
  const { ic, esc, fmt, rwf, avatar } = MZ;
  const $ = (s) => document.querySelector(s);
  const CFG = document.getElementById('mz-config').dataset;
  const CSRF = document.querySelector('meta[name="csrf-token"]').content;

  /* ================= STATE ================= */
  let S, TODAY, COURSES, PROGRESS, CERTS, TASKS, PENDING;
  function load(state) {
    S = state;
    TODAY = new Date(S.today + 'T12:00:00');
    COURSES = S.courses.map((c) => ({ ...c, id: String(c.id) }));
    PROGRESS = S.progress; // {courseId: index of the next lesson}
    CERTS = S.certs;
    TASKS = S.tasks.map((t) => ({ ...t, id: String(t.id), course: String(t.course) }));
    PENDING = S.pending.map(String);
  }
  load(JSON.parse(document.getElementById('mz-state').textContent));

  async function api(path, { method = 'GET', body, form } = {}) {
    const opts = { method, credentials: 'same-origin', headers: { 'X-CSRFToken': CSRF, Accept: 'application/json' } };
    if (form) opts.body = form;
    else if (body !== undefined) { opts.headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(body); }
    let res;
    try { res = await fetch(CFG.api + path, opts); } catch (err) { throw new Error('Connection problem. Check your internet and try again.'); }
    if (res.status === 401) { location.reload(); throw new Error('Please sign in again.'); }
    let data = {};
    try { data = await res.json(); } catch (err) { /* not JSON */ }
    if (!res.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
    if (data.state) { load(data.state); updateNav(); renderNotifs(); }
    else if (path === 'state/' && data.courses) { load(data); updateNav(); renderNotifs(); }
    return data;
  }
  // Run a request with its button disabled; errors go to onError (dialogs) or a toast.
  async function busy(btn, fn, onError) {
    if (btn) btn.disabled = true;
    try { return await fn(); } catch (err) { (onError || ((m) => say(m, false)))(err.message); return null; } finally { if (btn && btn.isConnected) btn.disabled = false; }
  }
  function say(msg, ok = true) {
    const use = document.querySelector('.mz-toast use');
    if (use) use.setAttribute('href', ok ? '#ic-checkc' : '#ic-alert');
    MZ.toast(msg);
  }
  function showErr(sel, msg) { const el = $(sel); if (el) { el.textContent = msg; el.classList.remove('hidden'); } }

  /* ================= HELPERS ================= */
  const byId = (id) => COURSES.find((c) => c.id === String(id));
  const TYPE_ICON = { video: 'video', reading: 'file', quiz: 'quiz', assignment: 'upload' };
  function lessonsOf(c) {
    if (!c._lessons) {
      let idx = 0;
      c._sections = c.sections.map((s, si) => ({
        title: s.title,
        lessons: s.lessons.map((l) => ({ id: String(l.id), type: l.type, title: l.title, dur: l.dur, pass: l.pass || 70, idx: idx++, section: si })),
      }));
      c._lessons = c._sections.flatMap((s) => s.lessons);
    }
    return c._lessons;
  }
  const isEnrolled = (c) => c.id in PROGRESS;
  const isPending = (c) => PENDING.includes(c.id);
  const enrolled = () => COURSES.filter(isEnrolled);
  const count = (c) => lessonsOf(c).length;
  const pct = (c) => (count(c) ? Math.round((PROGRESS[c.id] / count(c)) * 100) : 0);
  const isDone = (c) => count(c) > 0 && PROGRESS[c.id] >= count(c);
  const thumb = (c, size = '') => c.cover
    ? `<div class="thumb has-cover ${size}" style="background-image:url('${esc(c.cover)}')" aria-hidden="true">${size ? '' : `<span class="thumb-tag">${esc(c.cat)}</span>${c.isNew ? '<span class="thumb-new">New</span>' : ''}`}</div>`
    : `<div class="thumb ${size}" style="--g1:${esc(c.g[0])};--g2:${esc(c.g[1])}" aria-hidden="true">${size ? '' : `<span class="thumb-tag">${esc(c.cat)}</span>${c.isNew ? '<span class="thumb-new">New</span>' : ''}`}${ic(c.icon)}</div>`;
  const meter = (p, cls = '') => `<div class="meter ${cls} ${p >= 100 ? 'done' : ''}" role="progressbar" aria-label="Progress" aria-valuenow="${p}" aria-valuemin="0" aria-valuemax="100"><span style="--v:${p}%"></span></div>`;
  const stars = (c) => (c.rating == null ? '<span class="muted">No ratings yet</span>' : `<span class="stars">${ic('star')}${c.rating}</span>`);
  const newest = (a, b) => (b.published || '').localeCompare(a.published || '');
  const fmtDate = (iso) => new Date(iso + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  function dueInfo(t) {
    if (!t.due) return { days: Infinity, date: '—', label: 'No deadline' };
    const days = Math.round((new Date(t.due + 'T12:00:00') - TODAY) / 864e5);
    return { days, date: fmtDate(t.due), label: days < 0 ? 'Overdue' : days === 0 ? 'Due today' : days === 1 ? 'Due tomorrow' : `Due in ${days} days` };
  }
  const dueKey = (t) => t.due || '9999-12-31';
  // Weekly release: the last lesson index the student may open, and when the next section opens.
  const dripOf = (c) => (S.drip || {})[c.id];
  function lastOpenIndex(c) {
    const d = dripOf(c), ls = lessonsOf(c);
    if (!d) return ls.length - 1;
    const open = ls.filter((l) => l.section < d.unlocked);
    return open.length ? open[open.length - 1].idx : -1;
  }
  const opensOn = (c) => { const d = dripOf(c); return d ? fmtDate(d.next) : ''; };
  const taskForLesson = (l) => TASKS.find((t) => t.id === l.id);
  const minsToHM = (m) => `${Math.floor(m / 60)}h ${m % 60}m`;
  const bold = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');
  const certUrl = (id) => CFG.certificate.replace('CODE', encodeURIComponent(id));
  const verifyUrl = (id) => location.origin + CFG.verify.replace('CODE', encodeURIComponent(id));

  function updateNav() {
    const inProgress = enrolled().filter((c) => !isDone(c)).length;
    $('#navCourses').textContent = inProgress;
    $('#navCourses').classList.toggle('hidden', !inProgress);
    const todo = TASKS.filter((t) => t.status === 'todo').length;
    $('#navTasks').textContent = todo;
    $('#navTasks').classList.toggle('hidden', !todo);
  }
  function courseFinished(c) {
    const fresh = c && byId(c.id), hasCert = fresh && CERTS[fresh.id];
    say(hasCert ? '🎉 Course complete — your certificate is ready!' : '🎉 Course complete — well done!');
    MZ.go(hasCert ? 'certificates' : 'courses');
    if (fresh && !S.myRatings[fresh.id]) setTimeout(() => openRate(fresh), 900);
  }

  /* ================= NOTIFICATIONS ================= */
  function renderNotifs() {
    const list = S.notifications;
    $('#notifDot').classList.toggle('hidden', !list.some((n) => !n.read));
    $('#notifList').innerHTML = list.length ? list.map((n) => `
      <button class="dd-item ${n.read ? '' : 'unread'}" ${n.body ? `data-note="${n.id}"` : n.link ? `data-go="${esc(n.link)}"` : ''}>
        <span class="ic-wrap">${ic(n.icon || 'bell')}</span>
        <span><p>${bold(n.message)}</p><small>${esc([n.detail, n.when].filter(Boolean).join(' · '))}</small></span></button>`).join('')
      : `<div class="empty" style="padding:24px 12px">${ic('bell')}<b>No notifications yet</b>Updates about your courses appear here.</div>`;
  }
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-note]'); if (!b) return;
    const n = S.notifications.find((x) => String(x.id) === b.dataset.note); if (!n) return;
    MZ.openDialog(`<h3>${bold(n.message)}</h3><p class="dlg-sub">${esc([n.detail, n.when].filter(Boolean).join(' · '))}</p>
      <p style="white-space:pre-line">${esc(n.body)}</p>
      <div class="dlg-actions">${n.link ? `<button class="btn btn-ghost" data-close data-go="${esc(n.link)}">Open</button>` : ''}<button class="btn btn-primary" data-close>Close</button></div>`, { noFocus: true });
  });
  $('#markRead').addEventListener('click', async (e) => {
    const data = await busy(e.currentTarget, () => api('notifications/read/', { method: 'POST' }));
    if (data) say('All notifications marked as read');
  });

  /* ================= OVERVIEW ================= */
  const activityChart = MZ.columnChart($('#activityChart'), {
    data: S.activity, height: 220, label: 'Minutes studied per day, last 7 days',
    valueFmt: (v) => `${v} min`, tickFmt: (v) => String(v), xName: 'Day', yName: 'Minutes studied',
  });

  function renderOverview() {
    const last = S.lastCourse != null ? byId(S.lastCourse) : null;
    const main = last && isEnrolled(last) && !isDone(last) ? last : enrolled().find((c) => !isDone(c));
    if (main) {
      const ls = lessonsOf(main), next = ls[Math.min(PROGRESS[main.id], ls.length - 1)];
      $('#heroText').innerHTML = `You're <b>${pct(main)}%</b> through <b>${esc(main.title)}</b>.${next ? ` Next up: ${esc(next.title)}.` : ''}`;
      $('#heroContinue').setAttribute('href', `#/learn/${main.id}`);
    } else {
      $('#heroText').textContent = enrolled().length ? 'You have completed all your courses — time to pick a new one!' : 'Start your first course: browse the catalogue and enroll for free or with Mobile Money.';
      $('#heroContinue').setAttribute('href', '#/browse');
    }
    $('#streakTitle').textContent = S.streak ? `${S.streak}-day streak` : 'Start a streak';
    $('#streakText').textContent = S.studiedToday ? 'You studied today — keep it going!' : S.streak ? `Study today to make it ${S.streak + 1}.` : 'Complete a lesson today to begin.';

    const ens = enrolled(), done = ens.filter(isDone).length, inProg = ens.length - done;
    const graded = TASKS.filter((t) => t.status === 'graded' && t.score != null);
    const avg = graded.length ? Math.round(graded.reduce((a, t) => a + t.score, 0) / graded.length) + '%' : '—';
    const week = S.activity.reduce((a, d) => a + d.value, 0), diff = week - S.prevWeek;
    const tiles = [
      { label: 'Enrolled courses', value: ens.length, note: `${inProg} in progress`, icon: 'book', t: 't-blue' },
      { label: 'Completed courses', value: done, note: `${Object.keys(CERTS).length} certificate${Object.keys(CERTS).length === 1 ? '' : 's'} earned`, icon: 'award', t: 't-green' },
      { label: 'Learning time, 7 days', value: minsToHM(week), delta: `${diff >= 0 ? '+' : '−'}${minsToHM(Math.abs(diff))}`, dir: diff >= 0 ? 'up' : 'down', note: 'vs previous 7 days', icon: 'clock', t: 't-purple' },
      { label: 'Average score', value: avg, note: `across ${graded.length} graded task${graded.length === 1 ? '' : 's'}`, icon: 'target', t: 't-orange' },
    ];
    $('#statTiles').innerHTML = tiles.map((s) => `
      <div class="card stat">
        <span class="s-ico ${s.t}">${ic(s.icon)}</span>
        <div><div class="label">${esc(s.label)}</div><div class="value">${esc(s.value)}</div>
        <div class="delta ${s.dir || ''}">${s.delta ? ic(s.dir === 'up' ? 'trend' : 'trenddown') + `<b>${esc(s.delta)}</b>` : ''} ${esc(s.note)}</div></div>
      </div>`).join('');

    const prog = ens.filter((c) => !isDone(c));
    $('#continueList').innerHTML = prog.length ? prog.map((c) => {
      const ls = lessonsOf(c), d = PROGRESS[c.id], next = ls[Math.min(d, ls.length - 1)];
      return `<div class="list-row">${thumb(c, 'sm')}
        <div class="grow"><b>${esc(c.title)}</b><small>Lesson ${Math.min(d + 1, ls.length)} of ${ls.length}${next ? ` · Next: ${esc(next.title)}` : ''}</small>
          <div class="meter-row" style="margin-top:8px">${meter(pct(c), 'thin')}<span class="pct">${pct(c)}%</span></div></div>
        <a class="btn btn-primary btn-sm" href="#/learn/${c.id}" aria-label="Continue ${esc(c.title)}">${ic('playfill')}<span class="hide-sm">Continue</span></a></div>`;
    }).join('') : ens.length
      ? `<div class="empty">${ic('award')}<b>All caught up</b>Browse the catalogue to start something new.</div>`
      : `<div class="empty">${ic('compass')}<b>No courses yet</b>Pick a course in the catalogue to start learning.</div>`;

    activityChart.update({ data: S.activity });

    const upcoming = TASKS.filter((t) => t.status === 'todo').sort((a, b) => dueKey(a).localeCompare(dueKey(b))).slice(0, 5);
    $('#deadlineList').innerHTML = upcoming.length ? upcoming.map((t) => {
      const d = dueInfo(t), c = byId(t.course);
      return `<a class="list-row" href="${t.type === 'quiz' ? '#/quiz/' + t.id : '#/tasks'}" style="align-items:flex-start">
        <span class="row-ico ${t.type === 'quiz' ? 't-purple' : 't-orange'}">${ic(t.type === 'quiz' ? 'quiz' : 'upload')}</span>
        <div class="grow"><b>${esc(t.title)}</b><small>${esc(c ? c.title : '')}</small>
          <div style="margin-top:6px"><span class="badge ${d.days <= 3 ? 'warn' : 'neutral'}">${ic('clock')}${esc(d.label)}${t.due ? ' · ' + d.date : ''}</span></div></div></a>`;
    }).join('') : `<div class="empty">${ic('checkc')}<b>Nothing due</b>You're all caught up.</div>`;

    $('#announceList').innerHTML = S.announcements.length ? S.announcements.map((a) => `
      <div class="list-row" style="align-items:flex-start">${avatar(a.author, 'sm')}
        <div class="grow"><b>${esc(a.title)}</b><small>${esc(a.author)} · ${esc(a.when)}</small>${a.body ? `<p class="small" style="margin-top:4px">${esc(a.body)}</p>` : ''}</div></div>`).join('')
      : `<div class="empty">${ic('message')}<b>No announcements yet</b>News from your instructors appears here.</div>`;

    // New courses first, then the most popular ones
    const reco = COURSES.filter((c) => !isEnrolled(c) && !isPending(c)).sort((a, b) => (b.isNew - a.isNew) || (b.isNew ? newest(a, b) : b.learners - a.learners)).slice(0, 3);
    $('#recoList').innerHTML = reco.length ? reco.map((c) => `
      <div class="list-row">${thumb(c, 'sm')}
        <div class="grow"><b>${esc(c.title)}</b><small>${c.isNew ? '<span class="badge info" style="padding:1px 8px">New</span> ' : ''}${stars(c)} · ${esc(rwf(c.price))}</small></div>
        <button class="btn btn-ghost btn-sm" data-course="${c.id}">View</button></div>`).join('')
      : `<div class="empty">${ic('award')}<b>You're enrolled in everything</b>New courses will appear here.</div>`;
  }

  /* ================= MY COURSES ================= */
  let courseFilter = 'all';
  $('#courseFilter').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    courseFilter = b.dataset.f;
    $('#courseFilter').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
    renderMyCourses();
  });
  function renderMyCourses() {
    if (!enrolled().length && !PENDING.length) {
      $('#myCourseGrid').innerHTML = `<div class="card empty" style="grid-column:1/-1">${ic('book')}<b>No courses yet</b>Browse the catalogue and enroll in your first course.
        <div style="margin-top:14px"><a class="btn btn-primary btn-sm" href="#/browse">${ic('compass')}Browse courses</a></div></div>`;
      return;
    }
    const list = enrolled().filter((c) => courseFilter === 'all' || (courseFilter === 'done' ? isDone(c) : !isDone(c)));
    const pending = courseFilter === 'all' ? COURSES.filter(isPending) : [];
    $('#myCourseGrid').innerHTML = list.map((c) => {
      const ls = lessonsOf(c), p = pct(c), done = isDone(c), mine = S.myRatings[c.id];
      return `<article class="course-card">${thumb(c)}
        <div class="cc-body">
          <h4>${esc(c.title)}</h4>
          <div class="meta"><span>${ic('user')}${esc(c.instructor)}</span><span>${ic('book')}${ls.length} lessons</span><span>${ic('clock')}${c.hours} h</span></div>
          <div class="meter-row">${meter(p)}<span class="pct">${p}%</span></div>
          <div class="cc-foot">
            ${done ? `<span class="badge good">${ic('checkc')}Completed</span><span class="cc-actions"><button class="btn btn-ghost btn-sm rate-btn" data-rate="${c.id}" aria-label="Rate ${esc(c.title)}" title="Rate this course">${ic('star')}${mine ? mine : ''}</button><button class="btn btn-outline btn-sm" data-go="certificates">${ic('award')}Certificate</button></span>`
                   : `<span class="muted small">${PROGRESS[c.id]} of ${ls.length} lessons done</span><a class="btn btn-primary btn-sm" href="#/learn/${c.id}">${ic('playfill')}Continue</a>`}
          </div>
        </div></article>`;
    }).concat(pending.map((c) => `<article class="course-card">${thumb(c)}
        <div class="cc-body">
          <h4>${esc(c.title)}</h4>
          <div class="meta"><span>${ic('user')}${esc(c.instructor)}</span><span>${ic('book')}${count(c)} lessons</span><span>${ic('clock')}${c.hours} h</span></div>
          <div class="meter-row">${meter(0)}<span class="pct">0%</span></div>
          <div class="cc-foot"><span class="badge warn">${ic('clock')}Awaiting payment confirmation</span></div>
        </div></article>`)).join('') || `<div class="card empty" style="grid-column:1/-1">${ic('book')}<b>No courses here yet</b>Try another filter or browse the catalogue.</div>`;
  }

  /* ================= BROWSE ================= */
  const CATS = ['All', ...S.categories];
  const browse = { q: '', cat: 'All', sort: 'popular' };
  $('#catChips').innerHTML = CATS.map((c) => `<button class="chip ${c === 'All' ? 'on' : ''}" data-cat="${esc(c)}">${esc(c)}</button>`).join('');
  $('#catChips').addEventListener('click', (e) => {
    const b = e.target.closest('[data-cat]'); if (!b) return;
    browse.cat = b.dataset.cat;
    $('#catChips').querySelectorAll('.chip').forEach((x) => x.classList.toggle('on', x === b));
    renderBrowse();
  });
  $('#browseSearch').addEventListener('input', (e) => { browse.q = e.target.value; renderBrowse(); });
  $('#sortSel').addEventListener('change', (e) => { browse.sort = e.target.value; renderBrowse(); });
  $('#topSearch').addEventListener('submit', (e) => {
    e.preventDefault();
    browse.q = $('#topSearchInput').value;
    $('#browseSearch').value = browse.q;
    MZ.go('browse');
  });
  function renderBrowse() {
    const q = browse.q.trim().toLowerCase();
    const list = COURSES.filter((c) => (browse.cat === 'All' || c.cat === browse.cat) && (!q || (c.title + ' ' + c.instructor + ' ' + c.cat).toLowerCase().includes(q)));
    list.sort((a, b) => browse.sort === 'rating' ? (b.rating || 0) - (a.rating || 0) : browse.sort === 'price' ? a.price - b.price
      : browse.sort === 'newest' ? newest(a, b) : (b.isNew - a.isNew) || (b.learners - a.learners)); // popular, with new courses on top
    $('#browseCount').textContent = `${list.length} course${list.length === 1 ? '' : 's'}`;
    $('#browseGrid').innerHTML = list.map((c) => `
      <article class="course-card">${thumb(c)}
        <div class="cc-body">
          <h4>${esc(c.title)}</h4>
          <div class="meta"><span>${ic('user')}${esc(c.instructor)}</span></div>
          <div class="meta"><span>${stars(c)}</span><span>${ic('users')}${fmt(c.learners)} learner${c.learners === 1 ? '' : 's'}</span><span>${ic('clock')}${c.hours} h</span><span>${esc(c.level)}</span></div>
          <div class="cc-foot">
            <span class="price ${c.price === 0 ? 'free' : ''}">${esc(rwf(c.price))}</span>
            ${isEnrolled(c) ? `<span class="badge good">${ic('check')}Enrolled</span>`
              : isPending(c) ? `<span class="badge warn">${ic('clock')}Awaiting payment</span>`
              : `<button class="btn btn-primary btn-sm" data-course="${c.id}">View course</button>`}
          </div>
        </div></article>`).join('') || `<div class="card empty" style="grid-column:1/-1">${ic('search')}<b>No courses found</b>Try a different search or category.</div>`;
  }

  // Course detail dialog
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-course]'); if (!b) return;
    const c = byId(b.dataset.course);
    if (c) openCourse(c);
  });
  function openCourse(c) {
    lessonsOf(c);
    const total = c._lessons.length;
    let cta;
    if (isEnrolled(c)) cta = `<a class="btn btn-primary btn-block" style="margin-top:14px" href="#/learn/${c.id}" data-close>${ic('playfill')}Go to course</a>`;
    else if (isPending(c)) cta = `<div class="badge warn" style="margin-top:14px;width:100%;justify-content:center;padding:9px">${ic('clock')}Awaiting payment confirmation</div>
      <p class="muted small" style="margin-top:8px;text-align:center">We'll open the course as soon as your payment is confirmed.</p>`;
    else cta = `<button class="btn btn-primary btn-block" style="margin-top:14px" id="enrollBtn">${c.price === 0 ? 'Enroll for free' : 'Enroll now'}</button>
      ${c.price ? '<p class="muted small" style="margin-top:8px;text-align:center">Pay with MTN MoMo or Airtel Money</p>' : ''}
      <p class="small hidden" id="enrollErr" style="color:var(--bad);margin-top:8px;text-align:center"></p>`;
    MZ.openDialog(`
      <h3>${esc(c.title)}</h3>
      <p class="dlg-sub">${esc(c.instructor)} · ${esc(c.cat)} · ${esc(c.level)}</p>
      <div class="detail-grid">
        <div>
          <p>${esc(c.desc)}</p>
          <h4 class="ink" style="margin:18px 0 6px;font-size:15px">Course outline</h4>
          ${c._sections.map((s, i) => `<div class="outline-row"><span>${i + 1}. ${esc(s.title)}</span><span class="muted">${s.lessons.length} lessons</span></div>`).join('')}
        </div>
        <div>
          ${thumb(c)}
          <div style="display:flex;justify-content:space-between;align-items:center;margin-top:16px">
            <span class="price ${c.price === 0 ? 'free' : ''}" style="font-size:22px">${esc(rwf(c.price))}</span>
            <span class="stars">${ic('star')}${c.rating == null ? 'New' : c.rating} <span class="muted small" style="font-weight:400">(${fmt(c.learners)} learner${c.learners === 1 ? '' : 's'})</span></span>
          </div>
          ${cta}
          <ul class="includes">
            <li>${ic('video')}${total} lesson${total === 1 ? '' : 's'} · ${c.hours} hour${c.hours === 1 ? '' : 's'}</li>
            <li>${ic('quiz')}Quizzes and practical assignments</li>
            ${c.certificate ? `<li>${ic('award')}Certificate of completion</li>` : ''}
            <li>${ic('globe')}Learn on phone or computer</li>
          </ul>
        </div>
      </div>`, { cls: 'wide', noFocus: true });
    const btn = $('#enrollBtn');
    if (btn) btn.addEventListener('click', () => (c.price === 0 ? enrollFree(c, btn) : openPayment(c)));
  }
  async function enrollFree(c, btn) {
    const data = await busy(btn, () => api(`courses/${c.id}/enroll/`, { method: 'POST' }), (m) => showErr('#enrollErr', m));
    if (!data) return;
    MZ.closeDialog();
    say(`You're enrolled in ${c.title}!`);
    MZ.go('learn/' + c.id);
  }
  function openPayment(c) {
    const pay = S.payment;
    MZ.openDialog(`
      <h3>Pay for ${esc(c.title)}</h3>
      <p class="dlg-sub">${esc(rwf(c.price))} · one-time payment</p>
      <div class="pay-box"><ol class="pay-steps">
        <li>Open MTN MoMo or Airtel Money on your phone.</li>
        <li>Send <b class="ink">${esc(rwf(c.price))}</b> to <b class="ink">${esc(pay.number || 'our Mobile Money number')}</b>${pay.name ? ` (${esc(pay.name)})` : ''}.</li>
        <li>Copy the transaction ID from the confirmation SMS and paste it below.</li>
      </ol></div>
      <div class="field"><label for="payRef">Transaction ID</label><input id="payRef" autocomplete="off" maxlength="60" placeholder="For example 2389417765" /></div>
      <p class="small hidden" id="payErr" style="color:var(--bad)"></p>
      <div class="dlg-actions"><button class="btn btn-ghost" data-close>Cancel</button><button class="btn btn-primary" id="paySend">${ic('send')}I've paid — open my course</button></div>`);
    $('#paySend').addEventListener('click', async () => {
      const reference = $('#payRef').value.trim();
      if (reference.length < 4) { showErr('#payErr', 'Enter the transaction ID from your Mobile Money confirmation SMS.'); $('#payRef').focus(); return; }
      const data = await busy($('#paySend'), () => api(`courses/${c.id}/enroll/`, { method: 'POST', body: { reference } }), (m) => showErr('#payErr', m));
      if (!data) return;
      MZ.closeDialog();
      if (data.status === 'active') { say(`You're enrolled in ${c.title}!`); MZ.go('learn/' + c.id); return; }
      say("Thanks! We'll open the course as soon as your payment is confirmed.");
      MZ.go('courses');
    });
  }

  /* ================= LEARNING PLAYER ================= */
  const lp = { cid: null, idx: 0, tab: 'overview', lessonId: null, detail: null };
  const learnView = document.querySelector('[data-view="learn"]');
  function showLearnEmpty(title, text) {
    learnView.classList.add('no-course');
    $('#learnEmpty').innerHTML = `${ic('book')}<b>${esc(title)}</b>${esc(text)}
      <div style="margin-top:14px"><a class="btn btn-primary btn-sm" href="#/browse">${ic('compass')}Browse courses</a></div>`;
  }
  function renderLearn(cid, idxParam) {
    const c = cid ? byId(cid) : null;
    if (!c) return showLearnEmpty("You haven't started a course yet", 'Browse the catalogue and enroll to begin learning.');
    const ls = lessonsOf(c), done = PROGRESS[c.id];
    if (!ls.length) return showLearnEmpty('Lessons are on their way', 'Your instructor is still adding lessons to this course.');
    learnView.classList.remove('no-course');
    const maxOpen = lastOpenIndex(c);
    if (maxOpen < 0) return showLearnEmpty('Your first lessons open soon', `This course releases a new section every week. The first section opens on ${opensOn(c)}.`);
    let idx = idxParam == null || idxParam === '' || isNaN(+idxParam) ? Math.min(done, ls.length - 1) : +idxParam;
    idx = Math.max(0, Math.min(idx, done, ls.length - 1, maxOpen));
    if (lp.cid !== cid || lp.idx !== idx) lp.tab = 'overview';
    lp.cid = cid; lp.idx = idx; S.lastCourse = cid;
    const l = ls[idx], sec = c._sections[l.section], p = pct(c);
    if (lp.lessonId !== l.id) { lp.lessonId = l.id; lp.detail = null; loadDetail(l); }

    $('#lpCrumb').textContent = c.title;
    $('#lpTitle').textContent = l.title;
    $('#lpMeta').textContent = `${sec.title} · Lesson ${idx + 1} of ${ls.length} · ${l.dur}`;
    $('#lpCourseSel').innerHTML = enrolled().map((x) => `<option value="${x.id}" ${x.id === cid ? 'selected' : ''}>${esc(x.title)}</option>`).join('');
    $('#lpMeter').classList.toggle('done', p >= 100);
    $('#lpMeter').setAttribute('aria-valuenow', p);
    $('#lpMeter span').style.setProperty('--v', p + '%');
    $('#lpPct').textContent = p + '%';

    renderStage();

    // Prev / next
    const task = taskForLesson(l);
    $('#lpPrev').disabled = idx === 0;
    const nextBtn = $('#lpNext');
    const needsQuiz = idx === done && l.type === 'quiz' && !(task && task.status === 'graded');
    const needsSubmit = idx === done && l.type === 'assignment' && !(task && task.status !== 'todo');
    if (isDone(c) && idx === ls.length - 1) {
      if (CERTS[c.id]) { nextBtn.innerHTML = ic('award') + 'View certificate'; nextBtn.disabled = false; nextBtn.dataset.mode = 'cert'; }
      else { nextBtn.innerHTML = ic('checkc') + 'Course complete'; nextBtn.disabled = true; nextBtn.dataset.mode = ''; }
    }
    else if (idx < done && idx + 1 > maxOpen) { nextBtn.innerHTML = ic('lock') + `Next section opens ${opensOn(c)}`; nextBtn.disabled = true; nextBtn.dataset.mode = ''; }
    else if (needsQuiz || needsSubmit) { nextBtn.innerHTML = ic('lock') + (l.type === 'quiz' ? 'Pass the quiz to continue' : 'Submit to continue'); nextBtn.disabled = true; nextBtn.dataset.mode = ''; }
    else if (idx < done) { nextBtn.innerHTML = 'Next lesson' + ic('arrow'); nextBtn.disabled = false; nextBtn.dataset.mode = 'next'; }
    else { nextBtn.innerHTML = ic('check') + 'Mark complete &amp; continue'; nextBtn.disabled = false; nextBtn.dataset.mode = 'complete'; }

    renderLessonTab();
    renderCurriculum(c, idx);
  }
  function loadDetail(l) {
    api(`lessons/${l.id}/`).then((d) => {
      if (lp.lessonId !== l.id) return;
      lp.detail = d;
      renderStage();
      renderLessonTab();
    }).catch((err) => {
      if (lp.lessonId !== l.id) return;
      $('#lpBody').innerHTML = `<div class="empty">${ic('alert')}<b>Couldn't load this lesson</b>${esc(err.message)}</div>`;
    });
  }
  const currentDetail = (l) => (lp.detail && String(lp.detail.id) === l.id ? lp.detail : null);

  function renderStage() {
    const c = byId(lp.cid), ls = lessonsOf(c), l = ls[lp.idx], done = PROGRESS[c.id];
    const stage = $('#stage'), task = taskForLesson(l), d = currentDetail(l);
    stage.className = 'stage';
    if (l.type === 'video') {
      if (d && d.video) {
        stage.classList.add('has-video');
        stage.innerHTML = `<iframe src="${esc(d.video)}" title="${esc(l.title)}" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>`;
      } else {
        const mins = parseInt(l.dur, 10) || 10;
        stage.innerHTML = `<span class="s-title">${esc(c.title)} — ${esc(l.title)}</span>
          <button class="play" id="playBtn" aria-label="Play lesson video">${ic('playfill')}</button>
          <div class="s-bar"><span>0:00</span><div class="s-track"><span></span></div><span>${mins}:00</span></div>`;
        $('#playBtn').addEventListener('click', () => say(d ? 'The video for this lesson is coming soon. Read the overview below, then mark it complete.' : 'Loading the lesson…'));
      }
    } else if (l.type === 'reading') {
      stage.classList.add('reading');
      stage.innerHTML = `<div class="panel"><div class="p-ico">${ic('file')}</div><h3>${esc(l.title)}</h3><p>This lesson is a reading (${esc(l.dur)}). Read it below, then mark it complete.</p></div>`;
    } else if (l.type === 'quiz') {
      const st = task ? task.status : (l.idx < done ? 'graded' : 'todo');
      const extra = task && task.status === 'graded' ? ` · You scored <b>${task.score}%</b>` : task && task.lastScore != null ? ` · Last try <b>${task.lastScore}%</b>` : st === 'graded' ? ' · Completed' : '';
      stage.innerHTML = `<div class="panel"><div class="p-ico">${ic('quiz')}</div><h3>${esc(l.title)}</h3>
        <p>${esc(l.dur)} · Pass mark ${l.pass}%${extra}</p>
        ${st === 'graded'
          ? `<div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;align-items:center"><span class="badge good">${ic('checkc')}Completed</span><a class="btn btn-white btn-sm" href="#/quiz/${l.id}">Review answers</a></div>`
          : `<a class="btn btn-white" href="#/quiz/${l.id}">${ic('playfill')}${task && task.lastScore != null ? 'Retake quiz' : 'Start quiz'}</a>`}</div>`;
    } else {
      const sent = task && task.status !== 'todo';
      stage.innerHTML = `<div class="panel"><div class="p-ico">${ic('upload')}</div><h3>${esc(l.title)}</h3>
        <p>${!sent ? 'Upload your work for your instructor to review and grade.' : task.status === 'graded' ? `Graded by your instructor: <b>${task.score}%</b>.` : 'Submitted — your instructor will grade it soon.'}</p>
        ${sent ? `<span class="badge good">${ic('checkc')}${task.status === 'graded' ? 'Graded' : 'Submitted'}</span>` : `<button class="btn btn-white" id="stageSubmit">${ic('upload')}Submit assignment</button>`}</div>`;
      const sb = $('#stageSubmit');
      if (sb) sb.addEventListener('click', () => openSubmit(task || { id: l.id, type: 'assignment', title: l.title, course: c.id, due: null, status: 'todo', brief: '' }));
    }
  }
  $('#lpCourseSel').addEventListener('change', (e) => MZ.go('learn/' + e.target.value));
  $('#lpPrev').addEventListener('click', () => MZ.go(`learn/${lp.cid}/${lp.idx - 1}`));
  $('#lpNext').addEventListener('click', async () => {
    const btn = $('#lpNext'), c = lp.cid && byId(lp.cid);
    if (!c) return;
    const ls = lessonsOf(c), l = ls[lp.idx], mode = btn.dataset.mode;
    if (mode === 'cert') return MZ.go('certificates');
    if (mode === 'complete' && lp.idx === PROGRESS[c.id]) {
      const data = await busy(btn, () => api(`lessons/${l.id}/complete/`, { method: 'POST' }));
      if (!data) return;
      if (data.finished) return courseFinished(c);
      say('Lesson completed — nice work!');
    }
    MZ.go(`learn/${c.id}/${Math.min(lp.idx + 1, ls.length - 1)}`);
  });

  $('#lpTabs').addEventListener('click', (e) => {
    const b = e.target.closest('[data-tab]'); if (!b) return;
    lp.tab = b.dataset.tab;
    renderLessonTab();
  });
  function renderLessonTab() {
    const c = byId(lp.cid), l = lessonsOf(c)[lp.idx], d = currentDetail(l);
    $('#lpTabs').querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.tab === lp.tab));
    const body = $('#lpBody');
    if (!d) { body.innerHTML = '<p class="muted">Loading lesson…</p>'; return; }
    if (lp.tab === 'overview') {
      const task = taskForLesson(l);
      body.innerHTML = `<p>In this lesson, <b>${esc(c.instructor)}</b> walks you through <b>${esc(l.title.replace(/^(Quiz|Assignment|Final project): /, ''))}</b> with practical examples you can use straight away.</p>
        <h4>What you'll learn</h4><ul class="checks">${d.points.map((p) => `<li>${ic('checkc')}<span>${esc(p)}</span></li>`).join('')}</ul>
        ${l.type === 'assignment' && task && task.brief ? `<h4>Assignment brief</h4><p>${esc(task.brief)}</p>` : ''}
        ${task && task.feedback ? `<h4>Feedback from your instructor</h4><p>${esc(task.feedback)}</p>` : ''}
        ${d.body ? `<h4>${l.type === 'reading' ? 'Reading' : 'Lesson notes'}</h4><div class="rich">${d.body}</div>` : ''}`;
    } else if (lp.tab === 'notes') {
      body.innerHTML = `<div class="field" style="margin-bottom:12px"><label for="noteText">Notes for this lesson (only you can see them)</label>
        <textarea id="noteText" placeholder="Write down key points, questions or ideas…">${esc(d.note || '')}</textarea></div>
        <button class="btn btn-primary btn-sm" id="saveNote">${ic('check')}Save note</button>`;
      $('#saveNote').addEventListener('click', async () => {
        const text = $('#noteText').value;
        const ok = await busy($('#saveNote'), () => api(`lessons/${l.id}/note/`, { method: 'POST', body: { text } }));
        if (ok) { d.note = text; say('Note saved'); }
      });
    } else if (lp.tab === 'resources') {
      body.innerHTML = d.resources.length ? `<div class="list">${d.resources.map((r) => `<div class="list-row"><span class="row-ico t-blue">${ic('file')}</span><div class="grow"><b>${esc(r.name)}</b><small>${esc(r.size)}</small></div>
        <a class="btn btn-ghost btn-sm" href="${esc(r.url)}" download>${ic('download')}<span class="hide-sm">Download</span></a></div>`).join('')}</div>`
        : `<div class="empty">${ic('file')}<b>No downloads for this lesson</b>Slides and worksheets appear here when your instructor adds them.</div>`;
    } else if (!d.qaEnabled) {
      body.innerHTML = `<div class="empty">${ic('message')}<b>Q&amp;A is turned off for this course</b>Questions? Contact us using the details in the menu.</div>`;
    } else {
      body.innerHTML = `${d.qa.length ? '' : '<p class="muted" style="margin-bottom:6px">No questions yet. Be the first to ask.</p>'}
        ${d.qa.map((x) => `<div class="qa-item"><div class="who">${avatar(x.who, 'sm')}<span><b>${esc(x.who)}</b> · ${esc(x.when)}</span></div><p>${esc(x.q)}</p>
        ${x.a ? `<div class="answer"><b class="ink">${esc(c.instructor)}</b> <span class="badge info" style="margin-left:4px">Instructor</span><p style="margin-top:4px">${esc(x.a)}</p></div>` : `<span class="badge neutral" style="margin-top:8px">${ic('clock')}Waiting for instructor reply</span>`}</div>`).join('')}
        <div class="field" style="margin:16px 0 10px"><label for="askText">Ask a question</label><textarea id="askText" placeholder="Your question for the instructor and classmates…" style="min-height:80px"></textarea></div>
        <button class="btn btn-primary btn-sm" id="askBtn">${ic('send')}Post question</button>`;
      $('#askBtn').addEventListener('click', async () => {
        const text = $('#askText').value.trim();
        if (!text) return $('#askText').focus();
        const data = await busy($('#askBtn'), () => api(`lessons/${l.id}/questions/`, { method: 'POST', body: { text } }));
        if (!data) return;
        d.qa = data.qa;
        say('Question posted — your instructor will be notified');
        renderLessonTab();
      });
    }
  }
  function renderCurriculum(c, cur) {
    const done = PROGRESS[c.id];
    $('#currSub').textContent = `${Math.min(done, c._lessons.length)} of ${c._lessons.length} lessons complete`;
    const maxOpen = lastOpenIndex(c), drip = dripOf(c);
    $('#currList').innerHTML = c._sections.map((s, si) => {
      const sDone = s.lessons.filter((l) => l.idx < done).length;
      const waiting = drip && si >= drip.unlocked;
      return `<div class="sec-head"><span>${si + 1}. ${esc(s.title)}</span><small>${waiting ? (si === drip.unlocked ? 'Opens ' + opensOn(c) : 'Later') : `${sDone}/${s.lessons.length}`}</small></div>` +
        s.lessons.map((l) => {
          const st = l.idx > maxOpen ? 'locked' : l.idx < done ? 'done' : l.idx === done ? 'next' : 'locked';
          return `<button class="lesson ${st} ${l.idx === cur ? 'current' : ''}" data-lesson="${l.idx}" ${st === 'locked' ? 'aria-disabled="true"' : ''} ${l.idx === cur ? 'aria-current="step"' : ''}>
            <span class="l-ico">${st === 'done' ? ic('check') : st === 'locked' ? ic('lock') : ''}</span>
            <span>${esc(l.title)}</span><span class="l-dur">${ic(TYPE_ICON[l.type])}${esc(l.dur)}</span></button>`;
        }).join('');
    }).join('');
    // Scroll only the lesson list (not the page) so the current lesson is visible
    const curEl = $('#currList .lesson.current'), list = $('#currList');
    if (curEl && list.scrollHeight > list.clientHeight) {
      list.scrollTop += curEl.getBoundingClientRect().top - list.getBoundingClientRect().top - list.clientHeight / 3;
    }
  }
  $('#currList').addEventListener('click', (e) => {
    const b = e.target.closest('[data-lesson]'); if (!b) return;
    if (b.classList.contains('locked')) {
      const c = byId(lp.cid);
      return say(+b.dataset.lesson > lastOpenIndex(c) ? `This section opens on ${opensOn(c)}` : 'Finish the earlier lessons to unlock this one', false);
    }
    MZ.go(`learn/${lp.cid}/${b.dataset.lesson}`);
  });

  /* ================= TASKS ================= */
  let taskFilter = 'all';
  $('#taskFilter').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    taskFilter = b.dataset.f;
    $('#taskFilter').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
    renderTasks();
  });
  function statusBadge(t) {
    if (t.status === 'graded') return `<span class="badge good">${ic('checkc')}Graded</span>`;
    if (t.status === 'submitted') return `<span class="badge info">${ic('check')}Submitted</span>`;
    if (t.lastScore != null) return `<span class="badge bad">${ic('alert')}Retake needed</span>`;
    if (t.resubmit) return `<span class="badge warn">${ic('reply')}Resubmit</span>`;
    const d = dueInfo(t);
    return d.days <= 3 ? `<span class="badge warn">${ic('alert')}Due soon</span>` : `<span class="badge neutral">${ic('clock')}To do</span>`;
  }
  function renderTasks() {
    const todo = TASKS.filter((t) => t.status === 'todo'), sub = TASKS.filter((t) => t.status === 'submitted');
    const gr = TASKS.filter((t) => t.status === 'graded' && t.score != null);
    const avg = gr.length ? Math.round(gr.reduce((a, t) => a + t.score, 0) / gr.length) + '%' : '—';
    const nextDue = todo.filter((t) => t.due).sort((a, b) => a.due.localeCompare(b.due))[0];
    $('#taskStats').innerHTML = [
      ['To do', todo.length, 'clipboard', 't-orange', todo.length ? (nextDue ? `Next due ${dueInfo(nextDue).date}` : 'No deadlines') : 'Nothing due'],
      ['Waiting for a grade', sub.length, 'clock', 't-blue', 'Submitted to instructors'],
      ['Average score', avg, 'target', 't-green', `${gr.length} graded`],
    ].map(([l, v, i, t, n]) => `<div class="card stat"><span class="s-ico ${t}">${ic(i)}</span><div><div class="label">${l}</div><div class="value">${v}</div><div class="delta">${esc(n)}</div></div></div>`).join('');

    const order = { todo: 0, submitted: 1, graded: 2 };
    const list = TASKS.filter((t) => taskFilter === 'all' || t.status === taskFilter)
      .sort((a, b) => order[a.status] - order[b.status] || (a.status === 'graded' ? dueKey(b).localeCompare(dueKey(a)) : dueKey(a).localeCompare(dueKey(b))));
    $('#taskRows').innerHTML = list.map((t) => {
      const c = byId(t.course);
      let action;
      if (t.status === 'todo') action = t.type === 'quiz' ? `<a class="btn btn-primary btn-sm" href="#/quiz/${t.id}">${ic('playfill')}${t.lastScore != null ? 'Retake quiz' : 'Start quiz'}</a>` : `<button class="btn btn-primary btn-sm" data-submit="${t.id}">${ic('upload')}Submit</button>`;
      else if (t.status === 'submitted') action = `<span class="muted small">Sent ${esc(t.submitted || '')}</span>`;
      else if (t.type === 'quiz') action = `<a class="ink" href="#/quiz/${t.id}" style="font-size:16px;font-weight:700" title="Review your answers">${t.score}%</a>`;
      else action = `<b class="ink" style="font-size:16px">${t.score}%</b>${t.feedback ? `<br><button class="link-btn small" data-feedback="${t.id}">Feedback</button>` : ''}`;
      return `<tr>
        <td><div class="cell-main"><span class="row-ico ${t.type === 'quiz' ? 't-purple' : 't-orange'}">${ic(t.type === 'quiz' ? 'quiz' : 'upload')}</span><span><b>${esc(t.title)}</b><small>${t.type === 'quiz' ? 'Quiz' : 'Assignment'}</small></span></div></td>
        <td class="muted">${esc(c ? c.title : '')}</td>
        <td class="nowrap">${dueInfo(t).date}</td>
        <td>${statusBadge(t)}</td>
        <td class="num">${action}</td></tr>`;
    }).join('') || `<tr><td colspan="5"><div class="empty">${ic('checkc')}<b>Nothing here</b>${TASKS.length ? 'No tasks match this filter.' : 'Quizzes and assignments from your courses appear here.'}</div></td></tr>`;
  }
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-submit]');
    if (b) { const t = TASKS.find((x) => x.id === b.dataset.submit); if (t) openSubmit(t); }
    const f = e.target.closest('[data-feedback]');
    if (f) {
      const t = TASKS.find((x) => x.id === f.dataset.feedback);
      if (t) MZ.openDialog(`<h3>${esc(t.title)}</h3><p class="dlg-sub">Graded ${t.score}% · ${esc(byId(t.course).instructor)}</p><p>${esc(t.feedback)}</p>
        <div class="dlg-actions"><button class="btn btn-primary" data-close>Close</button></div>`, { noFocus: true });
    }
  });
  const MAX_UPLOAD = 20 * 1024 * 1024;
  function openSubmit(t) {
    const c = byId(t.course);
    MZ.openDialog(`
      <h3>Submit: ${esc(t.title.replace(/^Assignment: /, ''))}</h3>
      <p class="dlg-sub">${esc(c.title)}${t.due ? ' · Due ' + dueInfo(t).date : ''}</p>
      <div style="background:var(--surface-2);border:1px solid var(--border);border-radius:12px;padding:14px;margin-bottom:16px">
        <b class="ink">Assignment brief</b><p style="margin-top:4px;font-size:14px">${esc(t.brief || 'Complete the task described in the lesson and upload your work.')}</p>
      </div>
      ${t.resubmit && t.feedback ? `<div class="pay-box" style="border-color:var(--warn)"><b class="ink">Your instructor asked you to resubmit</b><p style="margin-top:4px;font-size:14px">${esc(t.feedback)}</p></div>` : ''}
      <label class="dropzone" id="dropzone">${ic('upload')}<div><b>Click to upload</b> or drag your file here</div><small>PDF, Word, Excel, PowerPoint, images, ZIP or code · up to 20 MB</small><input type="file" id="asgFile" accept=".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv,.png,.jpg,.jpeg,.zip,.py,.html,.css,.js" /></label>
      <div class="field" style="margin-top:16px"><label for="asgNote">Comment for your instructor (optional)</label><textarea id="asgNote" maxlength="2000" placeholder="Anything you'd like your instructor to know, or a link to your work…"></textarea></div>
      <p class="small hidden" id="asgErr" style="color:var(--bad)">Please attach a file or write your answer in the comment box.</p>
      <div class="dlg-actions"><button class="btn btn-ghost" data-close>Cancel</button><button class="btn btn-primary" id="asgSend">${ic('send')}Submit assignment</button></div>`, { noFocus: true });
    $('#asgFile').addEventListener('change', (e) => {
      const f = e.target.files[0];
      if (f) $('#dropzone div').innerHTML = `<b class="ink">${esc(f.name)}</b> · ${(f.size / 1024).toFixed(0)} KB`;
    });
    $('#asgSend').addEventListener('click', async () => {
      const file = $('#asgFile').files[0], note = $('#asgNote').value.trim();
      if (!file && !note) return showErr('#asgErr', 'Please attach a file or write your answer in the comment box.');
      if (file && file.size > MAX_UPLOAD) return showErr('#asgErr', 'The file is larger than 20 MB.');
      const form = new FormData();
      if (file) form.append('file', file);
      form.append('note', note);
      const data = await busy($('#asgSend'), () => api(`assignments/${t.id}/submit/`, { method: 'POST', form }), (m) => showErr('#asgErr', m));
      if (!data) return;
      MZ.closeDialog();
      if (data.finished) return courseFinished(c);
      say('Assignment submitted — your instructor has been notified');
      MZ.go(location.hash.startsWith('#/learn') ? `learn/${c.id}` : 'tasks');
    });
  }

  /* ================= QUIZ ================= */
  let qz = null, timer = null;
  const clock = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  async function renderQuiz(id) {
    clearInterval(timer);
    qz = null;
    const t = TASKS.find((x) => x.id === id && x.type === 'quiz');
    if (!t) { say('This quiz is not open yet', false); return MZ.go('tasks'); }
    const c = byId(t.course);
    $('#qzCrumb').textContent = t.title;
    $('#qzTitle').textContent = t.title;
    $('#qzMeta').textContent = `${c.title} · Loading…`;
    $('#qzResult').innerHTML = '';
    $('#qzQuestions').innerHTML = '';
    $('#qzDots').innerHTML = '';
    $('#qzAnswered').textContent = '';
    $('#qzTimer span').textContent = '—';
    let data;
    try { data = await api(`quizzes/${id}/`); } catch (err) { say(err.message, false); return MZ.go('tasks'); }
    if (location.hash !== '#/quiz/' + id) return; // the student moved on while loading
    const qs = data.questions;
    if (!qs.length) {
      $('#qzMeta').textContent = c.title;
      $('#qzQuestions').innerHTML = `<div class="card empty">${ic('quiz')}<b>Questions coming soon</b>Your instructor hasn't added the questions for this quiz yet.</div>`;
      $('#qzSubmit').classList.add('hidden');
      $('#qzBack').classList.remove('hidden');
      return;
    }
    qz = { t, id, qs, ans: new Array(qs.length).fill(null), submitted: !!data.review, review: data.review, left: data.timeLimit, passMark: data.passMark, started: Date.now() };
    $('#qzMeta').textContent = `${c.title} · ${qs.length} questions${t.due ? ' · Due ' + dueInfo(t).date : ''}`;
    $('#qzPassNote').textContent = `Pass mark: ${data.passMark}%. You can review your answers after submitting.`;
    if (qz.submitted) { qz.ans = [...data.review.answers]; showResult(data.review.score, data.review.correctCount); }
    drawQuestions();
    if (!qz.submitted) startTimer();
    $('#qzTimer span').textContent = qz.submitted ? 'Finished' : clock(qz.left);
  }
  function startTimer() {
    clearInterval(timer);
    timer = setInterval(() => {
      if (!qz || !location.hash.startsWith('#/quiz')) return clearInterval(timer);
      qz.left = Math.max(0, qz.left - 1);
      $('#qzTimer span').textContent = clock(qz.left);
      if (!qz.left) { clearInterval(timer); submitQuiz(true); }
    }, 1000);
  }
  function drawQuestions() {
    const { qs, ans, submitted, review } = qz;
    const full = submitted && review && Array.isArray(review.correct); // passed: answers are revealed
    $('#qzQuestions').innerHTML = qs.map((q, i) => `
      <div class="card q-card" id="q${i}">
        <div class="q-num">Question ${i + 1} of ${qs.length}</div>
        <h4>${esc(q.q)}</h4>
        ${q.o.map((o, j) => {
          let cls = ans[i] === j ? 'sel' : '', mark = '';
          if (submitted) {
            cls = '';
            if (full && j === review.correct[i]) { cls = 'correct'; mark = `<span class="mark">${ic('checkc')}Correct answer</span>`; }
            else if (ans[i] === j) {
              const right = !full && review.marks[i];
              cls = right ? 'correct' : 'wrong';
              mark = `<span class="mark">${ic(right ? 'checkc' : 'xc')}${right ? 'Correct' : 'Your answer'}</span>`;
            }
          }
          return `<label class="opt ${cls}"><input type="radio" name="q${i}" value="${j}" ${ans[i] === j ? 'checked' : ''} ${submitted ? 'disabled' : ''} /><span>${esc(o)}</span>${mark}</label>`;
        }).join('')}
        ${full && review.explanations[i] ? `<div class="q-explain">${ic('info')}<span>${esc(review.explanations[i])}</span></div>` : ''}
        ${submitted && ans[i] === null ? `<div class="q-explain">${ic('info')}<span>Not answered.</span></div>` : ''}
      </div>`).join('');
    updateQuizMeta();
  }
  function updateQuizMeta() {
    const { qs, ans, submitted, review } = qz;
    const full = submitted && review && Array.isArray(review.correct);
    const answered = ans.filter((a) => a !== null).length;
    $('#qzAnswered').textContent = submitted ? 'Review your answers below.' : `${answered} of ${qs.length} answered`;
    $('#qzDots').innerHTML = qs.map((q, i) => {
      const ok = submitted && (full ? ans[i] === review.correct[i] : review.marks[i]);
      return `<button class="${submitted ? (ok ? 'ok' : 'no') : ans[i] !== null ? 'ans' : ''}" data-q="${i}" aria-label="Go to question ${i + 1}">${i + 1}</button>`;
    }).join('');
    $('#qzSubmit').classList.toggle('hidden', submitted);
    $('#qzBack').classList.toggle('hidden', !submitted);
  }
  $('#qzQuestions').addEventListener('change', (e) => {
    if (!qz || qz.submitted || !e.target.name) return;
    const card = e.target.closest('.q-card');
    qz.ans[+e.target.name.slice(1)] = +e.target.value;
    card.querySelectorAll('.opt').forEach((o) => o.classList.toggle('sel', o.contains(e.target)));
    updateQuizMeta();
  });
  $('#qzDots').addEventListener('click', (e) => {
    const b = e.target.closest('[data-q]'); if (!b) return;
    document.getElementById('q' + b.dataset.q).scrollIntoView({ behavior: 'smooth', block: 'center' });
  });
  $('#qzSubmit').addEventListener('click', () => submitQuiz(false));
  async function submitQuiz(auto) {
    if (!qz || qz.submitted || qz.sending) return;
    const missing = qz.ans.filter((a) => a === null).length;
    if (missing && !auto) {
      MZ.openDialog(`<h3>Submit with ${missing} unanswered?</h3><p class="dlg-sub">Unanswered questions are marked as wrong.</p>
        <div class="dlg-actions"><button class="btn btn-ghost" data-close>Keep answering</button><button class="btn btn-primary" id="confirmSubmit">Submit anyway</button></div>`, { noFocus: true });
      $('#confirmSubmit').addEventListener('click', () => { MZ.closeDialog(); submitQuiz(true); });
      return;
    }
    clearInterval(timer);
    qz.sending = true;
    const quiz = qz;
    const elapsed = Math.round((Date.now() - quiz.started) / 1000);
    const data = await busy($('#qzSubmit'), () => api(`quizzes/${quiz.id}/submit/`, { method: 'POST', body: { answers: quiz.ans, elapsed } }));
    quiz.sending = false;
    if (qz !== quiz) return;
    if (!data) { if (quiz.left > 0) startTimer(); return; }
    const r = data.result;
    quiz.submitted = true;
    quiz.review = r;
    quiz.ans = r.answers;
    $('#qzTimer span').textContent = 'Finished';
    showResult(r.score, r.correctCount);
    drawQuestions();
    window.scrollTo({ top: 0, behavior: 'smooth' });
    if (data.finished) say('🎉 Course complete — your certificate is ready!');
  }
  function showResult(score, correct) {
    const t = qz.t, pass = score >= qz.passMark, c = byId(t.course);
    const finished = c && isDone(c);
    $('#qzResult').innerHTML = `<div class="result-banner ${pass ? 'pass' : 'fail'}">
      <span class="r-ico">${ic(pass ? 'check' : 'close')}</span>
      <div><span class="score">${score}%</span></div>
      <div style="flex:1;min-width:200px"><b>${pass ? 'Passed — well done!' : 'Not passed yet'}</b>
        <span class="muted">${correct} of ${qz.qs.length} correct · pass mark ${qz.passMark}%${pass ? (finished ? ' · course complete' : ' · next lesson unlocked') : ' · see which answers were wrong and try again'}</span></div>
      ${pass ? (finished ? `<a class="btn btn-primary" href="#/certificates">${ic('award')}View certificate</a>` : `<a class="btn btn-primary" href="#/learn/${t.course}">Continue course ${ic('arrow')}</a>`) : '<button class="btn btn-primary" id="retake">Retake quiz</button>'}
    </div>`;
    const r = $('#retake');
    if (r) r.addEventListener('click', () => renderQuiz(t.id));
  }

  /* ================= CERTIFICATES ================= */
  const certLogo = `<svg viewBox="0 0 76 56" aria-hidden="true"><path d="M4 52 21 6l16 26L53 6l17 46H58L50 28 37 48 24 28l-8 24z" fill="#1747d6"/><path d="M2 40C22 32 44 22 74 3" fill="none" stroke="#7aa8ff" stroke-width="4" stroke-linecap="round"/></svg>`;
  function certificate(c, cert) {
    return `<div class="cert-wrap"><div class="certificate"><div class="cert-inner">
      <div class="cert-brand">${certLogo}${esc(CFG.company)}</div>
      <div class="cert-title">Certificate of Completion</div>
      <div class="cert-sub">Muzira Online Courses</div>
      <div class="cert-text">This certifies that</div>
      <div class="cert-name">${esc(S.student.name)}</div>
      <div class="cert-text">has successfully completed the course</div>
      <div class="cert-course">${esc(c.title)}</div>
      <div class="cert-meta"><span>Issued <b>${esc(cert.date)}</b></span><span>Grade <b>${esc(cert.grade)}</b></span><span>ID <b>${esc(cert.id)}</b></span></div>
      <div class="cert-sign"><div><b>${esc(c.instructor)}</b><small>Instructor</small></div><div><b>${esc(CFG.company)}</b><small>Kigali, Rwanda</small></div></div>
      <div class="cert-seal">${ic('award')}</div>
    </div></div></div>`;
  }
  function renderCerts() {
    const earned = Object.keys(CERTS).map((id) => [byId(id), CERTS[id]]).filter(([c]) => c);
    $('#certGrid').innerHTML = earned.map(([c, cert]) => `
      <article class="card cert-card">
        ${certificate(c, cert)}
        <div class="cc-body">
          <h4>${esc(c.title)}</h4>
          <p class="muted small">Issued ${esc(cert.date)} · Certificate ID ${esc(cert.id)}</p>
          <div class="cert-actions">
            <button class="btn btn-primary btn-sm" data-cert="${c.id}">${ic('eye')}View</button>
            <a class="btn btn-ghost btn-sm" href="${esc(certUrl(cert.id))}?print=1" target="_blank" rel="noopener">${ic('download')}Download PDF</a>
            <button class="btn btn-ghost btn-sm" data-share="${esc(cert.id)}">${ic('share')}Share</button>
          </div>
        </div>
      </article>`).join('') || `<div class="card empty" style="grid-column:1/-1">${ic('award')}<b>No certificates yet</b>Complete a course to earn your first certificate.</div>`;
    const prog = enrolled().filter((c) => !isDone(c) && c.certificate);
    $('#certProgress').innerHTML = prog.map((c) => {
      const left = count(c) - PROGRESS[c.id];
      return `<div class="list-row">${thumb(c, 'sm')}<div class="grow"><b>${esc(c.title)}</b><small>${left} lesson${left === 1 ? '' : 's'} to go</small>
        <div class="meter-row" style="margin-top:8px">${meter(pct(c), 'thin')}<span class="pct">${pct(c)}%</span></div></div>
        <a class="btn btn-ghost btn-sm" href="#/learn/${c.id}">Continue</a></div>`;
    }).join('') || `<div class="empty">${ic('checkc')}<b>${enrolled().length ? 'All done' : 'Nothing in progress'}</b>${enrolled().length ? "You've finished every course you're enrolled in." : 'Enroll in a course to start earning a certificate.'}</div>`;
  }
  document.addEventListener('click', (e) => {
    const v = e.target.closest('[data-cert]');
    if (v) {
      const c = byId(v.dataset.cert), cert = CERTS[c.id];
      MZ.openDialog(`<h3>${esc(c.title)}</h3><p class="dlg-sub">Anyone can verify this certificate with its ID.</p>${certificate(c, cert)}
        <div class="dlg-actions"><button class="btn btn-ghost" data-share="${esc(cert.id)}">${ic('share')}Share</button><a class="btn btn-primary" href="${esc(certUrl(cert.id))}?print=1" target="_blank" rel="noopener">${ic('download')}Download PDF</a></div>`, { cls: 'wide', noFocus: true });
    }
    const s = e.target.closest('[data-share]');
    if (s) {
      const link = verifyUrl(s.dataset.share);
      const done = () => {
        if (s.closest('dialog')) s.innerHTML = ic('check') + 'Link copied'; // toasts sit behind open dialogs
        else say('Verification link copied: ' + link);
      };
      if (navigator.clipboard) navigator.clipboard.writeText(link).then(done, () => window.prompt('Copy this verification link:', link));
      else window.prompt('Copy this verification link:', link);
    }
    const r = e.target.closest('[data-rate]');
    if (r) { const c = byId(r.dataset.rate); if (c) openRate(c); }
  });

  /* ================= RATING ================= */
  function openRate(c) {
    if (!c) return;
    let chosen = S.myRatings[c.id] || 0;
    MZ.openDialog(`<h3>Rate ${esc(c.title)}</h3><p class="dlg-sub">Your rating helps other students choose a course.</p>
      <div class="rate-stars" id="rateStars">${[1, 2, 3, 4, 5].map((n) => `<button type="button" data-star="${n}" aria-label="${n} star${n > 1 ? 's' : ''}">${ic('star')}</button>`).join('')}</div>
      <p class="small hidden" id="rateErr" style="color:var(--bad);text-align:center"></p>
      <div class="dlg-actions"><button class="btn btn-ghost" data-close>Not now</button><button class="btn btn-primary" id="rateSend">Save rating</button></div>`, { noFocus: true });
    const paint = () => document.querySelectorAll('#rateStars button').forEach((b) => b.classList.toggle('on', +b.dataset.star <= chosen));
    paint();
    $('#rateStars').addEventListener('click', (e) => { const b = e.target.closest('[data-star]'); if (b) { chosen = +b.dataset.star; paint(); } });
    $('#rateSend').addEventListener('click', async () => {
      if (!chosen) return showErr('#rateErr', 'Choose from 1 to 5 stars.');
      const data = await busy($('#rateSend'), () => api(`courses/${c.id}/rate/`, { method: 'POST', body: { stars: chosen } }), (m) => showErr('#rateErr', m));
      if (!data) return;
      MZ.closeDialog();
      say('Thanks for rating this course!');
      refresh();
    });
  }

  /* ================= ACCOUNT ================= */
  $('#openProfile').addEventListener('click', () => {
    const st = S.student;
    MZ.openDialog(`<h3>My profile</h3><p class="dlg-sub">Your name appears on your certificates.</p>
      <div class="field-row">
        <div class="field"><label for="pfFirst">First name</label><input id="pfFirst" autocomplete="given-name" maxlength="60" value="${esc(st.firstName)}" /></div>
        <div class="field"><label for="pfLast">Last name</label><input id="pfLast" autocomplete="family-name" maxlength="60" value="${esc(st.lastName)}" /></div>
      </div>
      <div class="field"><label for="pfEmail">Email</label><input id="pfEmail" type="email" autocomplete="email" value="${esc(st.email)}" /></div>
      <p class="small hidden" id="pfErr" style="color:var(--bad)"></p>
      <div class="dlg-actions"><button class="btn btn-ghost" data-close>Cancel</button><button class="btn btn-primary" id="pfSave">${ic('check')}Save changes</button></div>`);
    $('#pfSave').addEventListener('click', async () => {
      const body = { first_name: $('#pfFirst').value.trim(), last_name: $('#pfLast').value.trim(), email: $('#pfEmail').value.trim() };
      if (!body.first_name || !body.last_name || !body.email) return showErr('#pfErr', 'Fill in your first name, last name and email.');
      const data = await busy($('#pfSave'), () => api('profile/', { method: 'POST', body }), (m) => showErr('#pfErr', m));
      if (!data) return;
      $('#userName').textContent = S.student.name;
      $('#userInitials').textContent = S.student.initials;
      $('#heroName').textContent = S.student.first;
      MZ.closeDialog();
      say('Profile saved');
      refresh();
    });
  });
  $('#openSettings').addEventListener('click', () => {
    MZ.openDialog(`<h3>Change password</h3><p class="dlg-sub">Use at least 8 characters that aren't easy to guess.</p>
      <div class="field"><label for="pwOld">Current password</label><input id="pwOld" type="password" autocomplete="current-password" /></div>
      <div class="field"><label for="pwNew">New password</label><input id="pwNew" type="password" autocomplete="new-password" /></div>
      <div class="field"><label for="pwNew2">Confirm new password</label><input id="pwNew2" type="password" autocomplete="new-password" /></div>
      <p class="small hidden" id="pwErr" style="color:var(--bad)"></p>
      <div class="dlg-actions"><button class="btn btn-ghost" data-close>Cancel</button><button class="btn btn-primary" id="pwSave">${ic('check')}Change password</button></div>`);
    $('#pwSave').addEventListener('click', async () => {
      const body = { old_password: $('#pwOld').value, new_password1: $('#pwNew').value, new_password2: $('#pwNew2').value };
      const data = await busy($('#pwSave'), () => api('password/', { method: 'POST', body }), (m) => showErr('#pwErr', m));
      if (!data) return;
      MZ.closeDialog();
      say('Password changed');
    });
  });

  /* ================= ROUTES ================= */
  const VIEWS = ['overview', 'courses', 'browse', 'learn', 'tasks', 'quiz', 'certificates'];
  function route(name, params) {
    if (name !== 'quiz') clearInterval(timer);
    if (name === 'overview') renderOverview();
    else if (name === 'courses') renderMyCourses();
    else if (name === 'browse') { renderBrowse(); if (params[0] && byId(params[0])) openCourse(byId(params[0])); }
    else if (name === 'learn') {
      const wanted = params[0] && PROGRESS[params[0]] !== undefined ? params[0] : null;
      const last = S.lastCourse != null && PROGRESS[S.lastCourse] !== undefined ? String(S.lastCourse) : null;
      const first = enrolled().find((c) => !isDone(c)) || enrolled()[0];
      renderLearn(wanted || last || (first && first.id), wanted ? params[1] : undefined);
    } else if (name === 'tasks') renderTasks();
    else if (name === 'quiz') renderQuiz(params[0]);
    else if (name === 'certificates') renderCerts();
  }
  // Re-draw the current view without scrolling (after saving something in a dialog)
  function refresh() {
    const [name, ...params] = location.hash.replace(/^#\/?/, '').split('/').map(decodeURIComponent);
    if (name !== 'quiz') route(VIEWS.includes(name) ? name : 'overview', params);
  }
  // Keep the course lists fresh: when the student comes back to the page, and every few minutes.
  // Never during a quiz or a lesson, or while a dialog is open.
  let loadedAt = Date.now();
  async function freshen(minAge) {
    if (CFG.preview || document.hidden || Date.now() - loadedAt < minAge) return;
    const name = location.hash.replace(/^#\/?/, '').split('/')[0] || 'overview';
    if (!['overview', 'courses', 'browse', 'tasks', 'certificates'].includes(name) || document.querySelector('dialog[open]')) return;
    loadedAt = Date.now();
    try { await api('state/'); refresh(); } catch (err) { /* stay on the current data */ }
  }
  document.addEventListener('visibilitychange', () => freshen(20000));
  window.addEventListener('focus', () => freshen(20000));
  setInterval(() => freshen(170000), 180000);
  MZ.onRoute(route);
  updateNav();
  renderNotifs();
  MZ.startRouter('overview');
})();
