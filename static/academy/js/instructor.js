/* =========================================================
   Muzira Online Courses — instructor dashboard (live data)
   Rendering follows the prototype. Data comes from the server
   (#mz-state) and every action is saved through the JSON API.
   ========================================================= */
(function () {
  'use strict';
  const { ic, esc, fmt, rwf, compact, avatar } = MZ;
  const $ = (s) => document.querySelector(s);
  const CFG = document.getElementById('mz-config').dataset;
  const CSRF = document.querySelector('meta[name="csrf-token"]').content;

  /* ================= STATE ================= */
  let S, COURSES, LEARNERS, SUBMISSIONS, GRADED, QUESTIONS, ANNOUNCEMENTS;
  function load(state) {
    S = state;
    COURSES = S.courses;
    LEARNERS = S.learners;
    SUBMISSIONS = S.submissions;
    GRADED = S.graded;
    QUESTIONS = S.questions;
    ANNOUNCEMENTS = S.announcements;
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
    if (data.state && data.state.me) { load(data.state); updateNav(); renderNotifs(); }
    return data;
  }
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
  const byId = (id) => COURSES.find((c) => c.id === +id);
  const published = () => COURSES.filter((c) => c.status === 'published');
  const withLearners = () => COURSES.filter((c) => c.status === 'published' || c.learners);
  const thumb = (c, size = '') => c.cover
    ? `<div class="thumb has-cover ${size}" style="background-image:url('${esc(c.cover)}')" aria-hidden="true">${size ? '' : `<span class="thumb-tag">${esc(c.cat)}</span>`}</div>`
    : `<div class="thumb ${size}" style="--g1:${esc(c.g[0])};--g2:${esc(c.g[1])}" aria-hidden="true">${size ? '' : `<span class="thumb-tag">${esc(c.cat)}</span>`}${ic(c.icon)}</div>`;
  const meter = (p, cls = '') => `<div class="meter ${cls}" role="progressbar" aria-label="Progress" aria-valuenow="${p}" aria-valuemin="0" aria-valuemax="100"><span style="--v:${p}%"></span></div>`;
  const fmtDate = (iso) => new Date(iso + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  const lastActive = (d) => (d === 0 ? 'Today' : d === 1 ? 'Yesterday' : `${d} days ago`);
  const bold = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');
  const previewUrl = (id) => `/courses/?preview=${id}#/browse/${id}`;
  const whoSees = (live, priv) => !live ? 'Hidden: it is a draft. Learners see it once you publish it.'
    : priv ? 'Hidden from Browse: it is private. Only learners with the invite link can join.'
    : 'Visible: every signed-in learner sees it in Browse Courses.';
  const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
  const STATUS = { done: ['info', 'award', 'Completed'], inactive: ['neutral', 'minusc', 'Inactive'], risk: ['warn', 'alert', 'At risk'], ontrack: ['good', 'checkc', 'On track'] };
  const statusHtml = (k) => `<span class="badge ${STATUS[k][0]}">${ic(STATUS[k][1])}${STATUS[k][2]}</span>`;
  const statTile = (s) => `<div class="card stat"><span class="s-ico ${s.t}">${ic(s.icon)}</span><div><div class="label">${esc(s.label)}</div><div class="value">${esc(s.value)}</div>
    <div class="delta ${s.dir || ''}">${s.delta ? ic(s.dir === 'down' ? 'trenddown' : 'trend') + `<b>${esc(s.delta)}</b>` : ''} ${esc(s.note || '')}</div></div></div>`;
  function updateNav() {
    $('#navGrading').textContent = SUBMISSIONS.length;
    $('#navGrading').classList.toggle('hidden', !SUBMISSIONS.length);
    const open = QUESTIONS.filter((q) => !q.a).length;
    $('#navMessages').textContent = open;
    $('#navMessages').classList.toggle('hidden', !open);
  }

  /* ================= NOTIFICATIONS ================= */
  function renderNotifs() {
    const list = S.notifications;
    $('#notifDot').classList.toggle('hidden', !list.some((n) => n.unread));
    $('#notifList').innerHTML = list.length ? list.map((n) => {
      const inner = `<span class="ic-wrap">${ic(n.icon)}</span><span><p>${bold(n.message)}</p><small>${esc(n.detail)}</small></span>`;
      return n.url ? `<a class="dd-item ${n.unread ? 'unread' : ''}" href="${esc(n.url)}">${inner}</a>`
        : `<button class="dd-item ${n.unread ? 'unread' : ''}" ${n.link ? `data-go="${esc(n.link)}"` : ''}>${inner}</button>`;
    }).join('') : `<div class="empty" style="padding:24px 12px">${ic('bell')}<b>No notifications yet</b>Submissions, questions and new learners appear here.</div>`;
  }
  $('#markRead').addEventListener('click', async (e) => {
    const data = await busy(e.currentTarget, () => api('teach/notifications/read/', { method: 'POST' }));
    if (data) say('All notifications marked as read');
  });

  /* ================= OVERVIEW ================= */
  const enrollChart = MZ.lineChart($('#enrollChart'), {
    data: S.enroll, height: 250, label: 'New enrollments per week, last 12 weeks',
    valueFmt: (v) => plural(v, 'new learner'), tickFmt: (v) => String(v), endFmt: (v) => String(v), xName: 'Week', yName: 'New learners',
  });
  function renderOverview() {
    const pub = published();
    const total = pub.reduce((a, c) => a + c.learners, 0);
    const compl = total ? Math.round(pub.reduce((a, c) => a + c.learners * c.completion, 0) / total) : 0;
    const quizzed = pub.filter((c) => c.quizAvg != null && c.learners), qw = quizzed.reduce((a, c) => a + c.learners, 0);
    const quiz = qw ? Math.round(quizzed.reduce((a, c) => a + c.learners * c.quizAvg, 0) / qw) + '%' : '—';
    const earn = COURSES.reduce((a, c) => a + c.earnings, 0), prev = S.earningsPrev;
    const openQ = QUESTIONS.filter((q) => !q.a).length;
    $('#heroText').innerHTML = `You have <b>${plural(SUBMISSIONS.length, 'submission')}</b> to grade and <b>${plural(openQ, 'learner question')}</b> waiting for an answer.`;
    $('#ratingTitle').textContent = S.rating.avg != null ? `${S.rating.avg} average rating` : 'No ratings yet';
    $('#ratingText').textContent = S.rating.count ? `from ${plural(S.rating.count, 'learner review')}` : 'Learners rate a course when they finish it';
    const thisWeek = S.enroll.length ? S.enroll[S.enroll.length - 1].value : 0;
    const change = prev ? Math.round(((earn - prev) / prev) * 100) : null;
    $('#statTiles').innerHTML = [
      { label: 'Active learners', value: fmt(total), delta: `+${thisWeek}`, dir: 'up', note: 'new this week', icon: 'users', t: 't-blue' },
      { label: 'Average completion', value: compl + '%', note: 'of learners finished', icon: 'target', t: 't-green' },
      { label: 'Average quiz score', value: quiz, note: 'best attempt per quiz', icon: 'quiz', t: 't-purple' },
      { label: `Earnings (${S.month})`, value: 'RWF ' + compact(earn), delta: change == null ? '' : `${change >= 0 ? '+' : '−'}${Math.abs(change)}%`, dir: change != null && change < 0 ? 'down' : 'up', note: change == null ? 'confirmed payments' : 'vs last month', icon: 'wallet', t: 't-orange' },
    ].map(statTile).join('');

    const atRisk = LEARNERS.filter((l) => ['risk', 'inactive'].includes(l.status)).length;
    const drafts = COURSES.filter((c) => c.status === 'draft');
    const items = [
      S.pendingPayments && { href: S.paymentsUrl, icon: 'wallet', t: 't-green', title: `${plural(S.pendingPayments, 'payment')} to confirm`, sub: 'Open the course once you see the Mobile Money payment' },
      SUBMISSIONS.length && { go: 'grading', icon: 'clipboard', t: 't-orange', title: `${plural(SUBMISSIONS.length, 'submission')} to grade`, sub: `Oldest: ${SUBMISSIONS[SUBMISSIONS.length - 1].when}` },
      openQ && { go: 'messages', icon: 'message', t: 't-blue', title: `${plural(openQ, 'unanswered question')}`, sub: 'Learners are waiting for your reply' },
      atRisk && { go: 'learners/risk', icon: 'alert', t: 't-purple', title: `${plural(atRisk, 'learner')} need${atRisk === 1 ? 's' : ''} support`, sub: 'At risk or inactive for over a week' },
      drafts.length && { go: 'builder/' + drafts[0].id, icon: 'edit', t: 't-teal', title: `${plural(drafts.length, 'course draft')}`, sub: `Finish “${drafts[0].title}”` },
    ].filter(Boolean);
    $('#attnList').innerHTML = items.length ? items.map((i) => {
      const inner = `<span class="row-ico ${i.t}">${ic(i.icon)}</span><span><b>${esc(i.title)}</b><small>${esc(i.sub)}</small></span>${ic('chevr', 'chev')}`;
      return i.href ? `<a class="attn" href="${esc(i.href)}">${inner}</a>` : `<button class="attn" data-go="${esc(i.go)}">${inner}</button>`;
    }).join('') : `<div class="empty">${ic('checkc')}<b>All caught up</b>Nothing is waiting on you.</div>`;

    const top = [...pub].sort((a, b) => b.learners - a.learners || a.title.localeCompare(b.title)).slice(0, 6);
    $('#topCourses').innerHTML = top.map((c) => `<tr class="clickable" data-go="analytics/${c.id}">
      <td><div class="cell-main">${thumb(c, 'sm')}<span><b>${esc(c.title)}</b><small>${esc(c.cat)} · ${esc(c.level)}</small></span></div></td>
      <td class="num">${fmt(c.learners)}</td>
      <td style="min-width:150px"><div class="meter-row">${meter(c.completion, 'thin')}<span class="pct">${c.completion}%</span></div></td>
      <td class="num">${c.rating ? `<span class="stars">${ic('star')}${c.rating}</span>` : '<span class="muted">—</span>'}</td>
      <td class="num nowrap">${c.price ? 'RWF ' + fmt(c.earnings) : '<span class="muted">Free</span>'}</td></tr>`).join('')
      || `<tr><td colspan="5"><div class="empty">${ic('book')}<b>No published courses yet</b>Create a course and publish it to see its results here.</div></td></tr>`;

    $('#feed').innerHTML = S.feed.length ? S.feed.map((f) => `<div class="feed-row">${avatar(f.who, 'sm')}<div><span><b>${esc(f.who)}</b> ${esc(f.verb)} <b>${esc(f.object)}</b></span><small>${esc([f.course, f.when].filter(Boolean).join(' · '))}</small></div></div>`).join('')
      : `<div class="empty">${ic('users')}<b>No activity yet</b>Learner activity appears here as people join and study.</div>`;
    enrollChart.update({ data: S.enroll });
  }

  /* ================= MY COURSES ================= */
  let courseFilter = 'all';
  $('#courseFilter').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    courseFilter = b.dataset.f;
    $('#courseFilter').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
    renderCourses();
  });
  function renderCourses() {
    const list = COURSES.filter((c) => courseFilter === 'all' || c.status === courseFilter);
    $('#courseRows').innerHTML = list.map((c) => `<tr>
      <td class="course-col"><div class="cell-main">${thumb(c, 'sm')}<span><b>${esc(c.title)}</b><small>${esc(c.cat)} · ${esc(c.level)} · ${plural(c.lessons, 'lesson')}</small>${S.me.owner ? `<small class="cell-sub">${ic('user')}${esc(c.instructor)}</small>` : ''}</span></div></td>
      <td>${c.status === 'published' ? `<span class="badge good">${ic('checkc')}Published</span>` : `<span class="badge warn" title="Learners can’t see drafts. Publish it to show it in Browse Courses.">${ic('eye')}Draft · hidden</span>`}${c.private ? ` <span class="badge info" title="Hidden from Browse Courses. Only learners with the invite link can join.">${ic('lock')}Private · invite only</span>` : ''}</td>
      <td class="num">${c.learners ? fmt(c.learners) : '—'}</td>
      <td style="min-width:140px">${c.status === 'published' ? `<div class="meter-row">${meter(c.completion, 'thin')}<span class="pct">${c.completion}%</span></div>` : '<span class="muted">—</span>'}</td>
      <td class="num">${c.rating ? `<span class="stars">${ic('star')}${c.rating}</span>` : '<span class="muted">—</span>'}</td>
      <td class="num nowrap">${esc(rwf(c.price))}</td>
      <td class="nowrap muted col-updated">${fmtDate(c.updated)}</td>
      <td class="num nowrap">
        <span class="row-actions">
          <a class="btn btn-ghost btn-xs" href="#/builder/${c.id}">${ic('edit')}Edit</a>
          ${c.status === 'published' ? `<a class="btn btn-ghost btn-xs" href="#/analytics/${c.id}">${ic('chart')}Results</a>` : `<button class="btn btn-primary btn-xs" data-publish="${c.id}">${ic('send')}Publish</button>`}
          <button class="btn btn-ghost btn-xs icon-only" data-manage-course="${c.id}" aria-label="More actions for ${esc(c.title)}" title="More actions">${ic('more')}</button>
        </span>
      </td></tr>`).join('') || `<tr><td colspan="8"><div class="empty">${ic('book')}<b>No courses here</b>${COURSES.length ? 'Try another filter.' : 'Create your first course to get started.'}</div></td></tr>`;
  }
  document.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-publish]'); if (!b) return;
    const c = byId(b.dataset.publish);
    const data = await busy(b, () => api(`teach/courses/${c.id}/publish/`, { method: 'POST' }));
    if (!data) return;
    say(`“${c.title}” is now live in the catalogue`);
    renderCourses();
  });
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-manage-course]'); if (b) openCourseMenu(byId(b.dataset.manageCourse));
  });
  function openCourseMenu(c) {
    const live = c.status === 'published';
    const item = (attrs, icon, title, note, cls = '') => `<button class="manage-item ${cls}" type="button" ${attrs}>${ic(icon)}<span><b>${title}</b><small>${note}</small></span></button>`;
    MZ.openDialog(`<h3>${esc(c.title)}</h3>
      <p class="dlg-sub">${live ? 'Published' : 'Draft'}${c.private ? ' · Private' : ''} · ${plural(c.learners, 'learner')}</p>
      <p class="who-sees ${live && !c.private ? 'ok' : 'no'}">${ic(live && !c.private ? 'eye' : 'lock')}${whoSees(live, c.private)}</p>
      <div class="manage-list">
        <a class="manage-item" href="${previewUrl(c.id)}">${ic('eye')}<span><b>Preview as a learner</b><small>See the course exactly as learners see it</small></span></a>
        <a class="manage-item" href="#/builder/${c.id}" data-close>${ic('edit')}<span><b>Edit course</b><small>Basics, curriculum, pricing and settings</small></span></a>
        ${live ? `<a class="manage-item" href="#/analytics/${c.id}" data-close>${ic('chart')}<span><b>View results</b><small>Drop-off, quiz results and completion</small></span></a>` : ''}
        ${live ? item('data-manage="unpublish"', 'eye', 'Move to drafts', 'Hide it from the catalogue. Enrolled learners keep their access.')
               : item('data-manage="publish"', 'send', 'Publish', 'Show it in the catalogue so learners can enroll.')}
        ${c.private && c.inviteUrl ? item('data-manage="invite"', 'copy', 'Copy invite link', 'Only people with this link can join.') : ''}
        ${item('data-manage="delete"', 'trash', 'Delete course', c.learners ? 'Not possible while learners are enrolled — move it to drafts instead.' : 'Removes the course and all its lessons for good.', 'danger')}
      </div>
      <p class="small hidden" id="cmErr" style="color:var(--bad);margin-top:12px"></p>`, { noFocus: true });
    const dlg = MZ.dialog;
    dlg.querySelectorAll('[data-manage]').forEach((btn) => btn.addEventListener('click', async () => {
      const action = btn.dataset.manage;
      if (action === 'invite') {
        const done = () => { btn.querySelector('b').textContent = 'Invite link copied'; };
        if (navigator.clipboard) navigator.clipboard.writeText(c.inviteUrl).then(done, () => window.prompt('Copy the invite link:', c.inviteUrl));
        else window.prompt('Copy the invite link:', c.inviteUrl);
        return;
      }
      if (action === 'delete') {
        if (c.learners) return showErr('#cmErr', 'Learners are enrolled in this course. Move it to drafts instead.');
        return confirmDelete(c);
      }
      const data = await busy(btn, () => api(`teach/courses/${c.id}/${action}/`, { method: 'POST' }), (m) => showErr('#cmErr', m));
      if (!data) return;
      MZ.closeDialog();
      say(action === 'publish' ? `“${c.title}” is now live in the catalogue` : `“${c.title}” moved to drafts`);
      renderCourses();
    }));
  }
  function confirmDelete(c) {
    MZ.openDialog(`<h3>Delete “${esc(c.title)}”?</h3>
      <p class="dlg-sub">The course, its sections, lessons, quiz questions and downloads are removed for good. This can’t be undone.</p>
      <p class="small hidden" id="cdErr" style="color:var(--bad)"></p>
      <div class="dlg-actions"><button class="btn btn-ghost" data-close>Cancel</button><button class="btn btn-danger" id="cdYes">${ic('trash')}Delete course</button></div>`, { noFocus: true });
    $('#cdYes').addEventListener('click', async () => {
      const data = await busy($('#cdYes'), () => api(`teach/courses/${c.id}/delete/`, { method: 'POST' }), (m) => showErr('#cdErr', m));
      if (!data) return;
      MZ.closeDialog();
      say(`“${c.title}” was deleted`);
      if (location.hash.startsWith('#/builder')) MZ.go('courses'); else renderCourses();
    });
  }

  /* ================= COURSE BUILDER ================= */
  let bd = null, step = 1, coverFile = null, coverPreview = '', dirty = false;
  const TYPE_LABEL = { video: 'Video', reading: 'Reading', quiz: 'Quiz', assignment: 'Assignment' };
  const blankBuilder = () => ({
    id: null, title: '', subtitle: '', cat: S.categories[0], level: 'Beginner', lang: 'English', desc: '', cover: '',
    instructor: S.instructors.length ? S.instructors[0].id : null,
    sections: [{ id: null, title: '', lessons: [{ id: null, type: 'video', title: '', dur: 10 }] }],
    pricing: 'paid', price: 15000, pass: 70, cert: true, qa: true, drip: false, private: false, status: 'draft', inviteUrl: '', learners: 0,
  });
  async function loadBuilder(id) {
    coverFile = null; dirty = false;
    if (id) {
      try { bd = (await api(`teach/courses/${id}/`)).course; } catch (err) { say(err.message, false); return MZ.go('courses'); }
    } else bd = blankBuilder();
    step = 1;
    fillBuilder();
  }
  function fillBuilder() {
    $('#bdCrumb').textContent = bd.id ? bd.title : 'New course';
    $('#bdHeading').textContent = bd.id ? 'Edit course' : 'Create a new course';
    const live = bd.status === 'published';
    $('#bdPublish').innerHTML = ic('send') + (live ? 'Update course' : 'Publish course');
    $('#bdSave').innerHTML = ic('file') + (live ? 'Save changes' : 'Save draft');
    $('#bdStatus').innerHTML = !bd.id ? `<span class="badge neutral">${ic('edit')}Not saved yet</span>`
      : (live && bd.private ? `<span class="badge info">${ic('lock')}Published · private</span> Only learners with the invite link can find it.`
      : live ? `<span class="badge good">${ic('checkc')}Published</span> Learners can find it in Browse Courses.`
      : `<span class="badge warn">${ic('eye')}Draft</span> Learners can’t see this course until you publish it.`)
        + ` <a class="link-btn" href="${previewUrl(bd.id)}">Preview as a learner</a>`;
    $('#bdAlert').classList.add('hidden');
    document.querySelectorAll('[data-b]').forEach((el) => {
      const k = el.dataset.b;
      if (el.type === 'checkbox') el.checked = !!bd[k];
      else if (el.type === 'radio') el.checked = el.value === bd[k];
      else el.value = bd[k] ?? '';
    });
    $('#bCover').value = '';
    $('#coverZone div').innerHTML = bd.cover ? '<b class="ink">Cover image added</b> · upload another to replace it' : '<b>Upload a cover image</b> or drag it here';
    renderSections();
    renderStep();
    refreshBuilderSide();
  }
  function renderStep() {
    document.querySelectorAll('[data-pane]').forEach((p) => p.classList.toggle('hidden', +p.dataset.pane !== step));
    document.querySelectorAll('#bdSteps .step').forEach((s) => {
      const n = +s.dataset.step;
      s.classList.toggle('on', n === step);
      s.classList.toggle('ok', n < step);
      s.querySelector('.n').innerHTML = n < step ? ic('check') : n;
    });
    $('#bdGrid').classList.toggle('wide', step === 2); // the curriculum needs the room
    $('#bdBack').style.visibility = step === 1 ? 'hidden' : 'visible';
    $('#bdNext').classList.toggle('hidden', step === 3);
    $('#priceRow').classList.toggle('hidden', bd.pricing === 'free');
    $('#earnField').classList.toggle('hidden', S.me.owner);
    $('#bEarn').value = 'RWF ' + fmt(Math.round(((+bd.price || 0) * S.share) / 100));
    $('#earnHint').textContent = S.share < 100 ? `After the ${100 - S.share}% platform fee.` : 'You receive the full price.';
    $('#inviteBox').classList.toggle('hidden', !bd.private);
    $('#inviteUrl').value = bd.inviteUrl || '';
    $('#inviteUrl').closest('.invite-row').classList.toggle('hidden', !bd.inviteUrl);
    $('#inviteHint').textContent = bd.inviteUrl ? 'Share this link with the learners you want to invite.' : 'Save the course to get its invite link.';
  }
  $('#bdSteps').addEventListener('click', (e) => { const s = e.target.closest('[data-step]'); if (s) { step = +s.dataset.step; renderStep(); } });
  $('#bdNext').addEventListener('click', () => { step = Math.min(3, step + 1); renderStep(); window.scrollTo({ top: 0, behavior: 'smooth' }); });
  $('#bdBack').addEventListener('click', () => { step = Math.max(1, step - 1); renderStep(); });

  // basic fields + settings
  $('#bdPanel').addEventListener('input', (e) => {
    const el = e.target, k = el.dataset.b;
    if (k) {
      bd[k] = el.type === 'checkbox' ? el.checked : el.type === 'number' ? +el.value : el.value;
      dirty = true;
      if (['pricing', 'price', 'private'].includes(k)) renderStep();
      refreshBuilderSide();
      return;
    }
    // curriculum inline edits
    const si = el.closest('[data-si]'), li = el.closest('[data-li]');
    if (!si) return;
    const sec = bd.sections[+si.dataset.si];
    if (el.dataset.f === 'stitle') sec.title = el.value;
    else if (li) {
      const lesson = sec.lessons[+li.dataset.li];
      if (el.dataset.f === 'ltitle') lesson.title = el.value;
      if (el.dataset.f === 'ltype') lesson.type = el.value;
      if (el.dataset.f === 'ldur') lesson.dur = +el.value;
    }
    dirty = true;
    if (el.dataset.f === 'ltype') renderSections();
    refreshBuilderSide();
  });
  $('#bCover').addEventListener('change', (e) => {
    const f = e.target.files[0];
    if (!f) return;
    if (f.size > 20 * 1024 * 1024) { say('The cover image is larger than 20 MB', false); e.target.value = ''; return; }
    coverFile = f; dirty = true;
    if (coverPreview) URL.revokeObjectURL(coverPreview);
    coverPreview = URL.createObjectURL(f);
    $('#coverZone div').innerHTML = `<b class="ink">${esc(f.name)}</b> selected`;
    refreshBuilderSide();
  });
  const MOVE_HINT = 'Drag to move, or use the up and down arrow keys';
  const menuItem = (act, icon, label, disabled = false, cls = '') =>
    `<button class="dd-item ${cls}" type="button" data-act="${act}" ${disabled ? 'disabled' : ''}>${ic(icon)}<span>${label}</span></button>`;
  const rowMenu = (label, items) => `<div class="dd row-menu"><button type="button" data-dd aria-label="${esc(label)}" title="More actions">${ic('more')}</button><div class="dd-menu narrow">${items}</div></div>`;
  function renderSections() {
    const lastSection = bd.sections.length - 1;
    $('#secList').innerHTML = bd.sections.map((s, si) => `
      <div class="sec-block" data-si="${si}">
        <div class="sec-top">
          <button class="grip" type="button" data-grip aria-label="Move section ${si + 1}. ${MOVE_HINT}" title="${MOVE_HINT}">${ic('grip')}</button>
          <span class="label">Section ${si + 1}</span>
          <input class="input" data-f="stitle" maxlength="120" value="${esc(s.title)}" placeholder="Section title, e.g. Getting started" aria-label="Section ${si + 1} title" />
          <span class="muted small nowrap hide-sm">${plural(s.lessons.length, 'lesson')}</span>
          ${rowMenu(`Section ${si + 1} actions`, menuItem('sec-up', 'up', 'Move section up', si === 0) + menuItem('sec-down', 'down', 'Move section down', si === lastSection)
            + '<div class="dd-sep"></div>' + menuItem('sec-del', 'trash', 'Delete section', false, 'danger'))}
        </div>
        ${s.lessons.length ? '<div class="lhead" aria-hidden="true"><span></span><span>Type</span><span>Title</span><span>Length</span><span>Content</span><span></span></div>' : '<p class="sec-empty">No lessons yet. Add one below.</p>'}
        ${s.lessons.map((l, li) => {
          const first = si === 0 && li === 0, last = si === lastSection && li === s.lessons.length - 1;
          const name = l.title || 'lesson ' + (li + 1);
          return `
          <div class="lrow" data-li="${li}">
            <button class="grip" type="button" data-grip aria-label="Move ${esc(name)}. ${MOVE_HINT}" title="${MOVE_HINT}">${ic('grip')}</button>
            <select class="input type" data-f="ltype" aria-label="Lesson type">${Object.keys(TYPE_LABEL).map((t) => `<option value="${t}" ${t === l.type ? 'selected' : ''}>${TYPE_LABEL[t]}</option>`).join('')}</select>
            <input class="input" data-f="ltitle" maxlength="160" value="${esc(l.title)}" placeholder="${l.type === 'quiz' ? 'Quiz title' : l.type === 'assignment' ? 'Assignment title' : 'Lesson title'}" aria-label="Lesson title" />
            <label class="dur"><input class="input" data-f="ldur" type="number" min="1" max="600" value="${l.dur}" aria-label="Length in minutes" /><span aria-hidden="true">min</span></label>
            <button class="btn btn-ghost btn-sm content-btn ${l.ready ? 'ready' : ''}" type="button" data-content="${li}" title="${esc(l.id ? (l.note || '') : 'Saves the draft first')}">${l.ready ? ic('checkc') : '<span class="dot" aria-hidden="true"></span>'}<span class="lbl">${l.ready ? 'Edit content' : 'Add content'}</span></button>
            ${rowMenu(`Actions for ${name}`, menuItem('les-up', 'up', 'Move up', first) + menuItem('les-down', 'down', 'Move down', last)
              + '<div class="dd-sep"></div>' + menuItem('les-del', 'trash', 'Delete lesson', false, 'danger'))}
          </div>`;
        }).join('')}
        <div class="sec-foot">
          <span class="sec-foot-label">Add</span>
          <button class="btn btn-ghost btn-sm" data-add-les="video">${ic('video')}Video</button>
          <button class="btn btn-ghost btn-sm" data-add-les="reading">${ic('file')}Reading</button>
          <button class="btn btn-ghost btn-sm" data-add-les="quiz">${ic('quiz')}Quiz</button>
          <button class="btn btn-ghost btn-sm" data-add-les="assignment">${ic('upload')}Assignment</button>
        </div>
      </div>`).join('');
  }
  const STARTED = 'Learners have already started this course. Deleting removes their progress, quiz results and submissions for it when you save. Delete it?';
  // Moves a lesson one step, crossing into the next or previous section at the ends. Returns its new place.
  function moveLesson(si, li, dir) {
    const from = bd.sections[si].lessons;
    let toSi = si, toLi = li + dir;
    if (toLi < 0) { if (si === 0) return null; toSi = si - 1; toLi = bd.sections[toSi].lessons.length; }
    else if (toLi > from.length - 1 && dir > 0) { if (si === bd.sections.length - 1) return null; toSi = si + 1; toLi = 0; }
    const [lesson] = from.splice(li, 1);
    bd.sections[toSi].lessons.splice(toLi, 0, lesson);
    return [toSi, toLi];
  }
  function moveSection(si, dir) {
    const to = si + dir;
    if (to < 0 || to >= bd.sections.length) return null;
    const [section] = bd.sections.splice(si, 1);
    bd.sections.splice(to, 0, section);
    return to;
  }
  function changed() { dirty = true; renderSections(); refreshBuilderSide(); }
  function focusGrip(si, li) {
    const block = $('#secList').querySelector(`[data-si="${si}"]`);
    const grip = li == null ? block && block.querySelector('.sec-top [data-grip]') : block && block.querySelector(`[data-li="${li}"] [data-grip]`);
    if (grip) grip.focus();
  }
  $('#secList').addEventListener('click', async (e) => {
    const si = e.target.closest('[data-si]'); if (!si) return;
    const sIdx = +si.dataset.si, sec = bd.sections[sIdx];
    const row = e.target.closest('[data-li]'), lIdx = row ? +row.dataset.li : null;
    const add = e.target.closest('[data-add-les]'), act = e.target.closest('[data-act]'), content = e.target.closest('[data-content]');
    if (add) {
      const type = add.dataset.addLes;
      sec.lessons.push({ id: null, type, title: '', dur: type === 'video' ? 10 : type === 'reading' ? 5 : 15 });
      changed();
      const rows = $('#secList').querySelectorAll(`[data-si="${sIdx}"] [data-f="ltitle"]`);
      rows[rows.length - 1].focus();
    } else if (act) {
      const a = act.dataset.act;
      if (a === 'les-up' || a === 'les-down') { if (moveLesson(sIdx, lIdx, a === 'les-up' ? -1 : 1)) changed(); }
      else if (a === 'sec-up' || a === 'sec-down') { if (moveSection(sIdx, a === 'sec-up' ? -1 : 1) != null) changed(); }
      else if (a === 'les-del') {
        if (bd.learners && sec.lessons[lIdx].id && !confirm(STARTED)) return;
        sec.lessons.splice(lIdx, 1); changed();
      } else if (a === 'sec-del') {
        if (bd.sections.length === 1) return say('A course needs at least one section', false);
        if (bd.learners && sec.lessons.some((l) => l.id) && !confirm(STARTED)) return;
        bd.sections.splice(sIdx, 1); changed();
      }
    } else if (content) {
      const lesson = sec.lessons[lIdx];
      if (!lesson.id || dirty) {
        const ok = await saveBuilder('draft', { quiet: true }); // the lesson must exist before it gets content
        if (!ok) return;
      }
      const saved = bd.sections[sIdx] && bd.sections[sIdx].lessons[lIdx];
      if (saved && saved.id) openContent(saved.id);
    }
  });
  // Arrow keys on a handle move the section or lesson
  $('#secList').addEventListener('keydown', (e) => {
    const grip = e.target.closest('[data-grip]');
    if (!grip || (e.key !== 'ArrowUp' && e.key !== 'ArrowDown')) return;
    e.preventDefault();
    const dir = e.key === 'ArrowUp' ? -1 : 1, sIdx = +grip.closest('[data-si]').dataset.si, row = grip.closest('[data-li]');
    if (row) { const to = moveLesson(sIdx, +row.dataset.li, dir); if (to) { changed(); focusGrip(...to); } }
    else { const to = moveSection(sIdx, dir); if (to != null) { changed(); focusGrip(to); } }
  });
  // Drag and drop with the handles (mouse and pen)
  let dragging = null;
  $('#secList').addEventListener('pointerdown', (e) => {
    const grip = e.target.closest('[data-grip]');
    if (!grip || e.pointerType === 'touch') return;
    (grip.closest('.lrow') || grip.closest('.sec-block')).draggable = true;
  });
  document.addEventListener('pointerup', () => { if (!dragging) $('#secList').querySelectorAll('[draggable="true"]').forEach((el) => { el.draggable = false; }); });
  $('#secList').addEventListener('dragstart', (e) => {
    const el = e.target;
    if (!el.classList || !el.draggable) return;
    const si = +el.closest('[data-si]').dataset.si;
    dragging = el.classList.contains('lrow') ? { kind: 'lesson', si, li: +el.dataset.li } : { kind: 'section', si };
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', '');
    requestAnimationFrame(() => el.classList.add('dragging'));
  });
  function dropTarget(e) {
    const block = e.target.closest && e.target.closest('.sec-block');
    if (!block || !dragging) return null;
    const si = +block.dataset.si;
    if (dragging.kind === 'section') {
      const r = block.getBoundingClientRect();
      return { el: block, si, after: e.clientY > r.top + r.height / 2 };
    }
    const row = e.target.closest('.lrow');
    if (row) { const r = row.getBoundingClientRect(); return { el: row, si, li: +row.dataset.li, after: e.clientY > r.top + r.height / 2 }; }
    const atEnd = !!e.target.closest('.sec-foot');
    return { el: block, si, li: atEnd ? bd.sections[si].lessons.length : 0, after: false, into: true };
  }
  function clearMarks() { $('#secList').querySelectorAll('.drop-before, .drop-after, .drop-into').forEach((x) => x.classList.remove('drop-before', 'drop-after', 'drop-into')); }
  $('#secList').addEventListener('dragover', (e) => {
    const t = dropTarget(e); if (!t) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
    clearMarks();
    t.el.classList.add(t.into ? 'drop-into' : t.after ? 'drop-after' : 'drop-before');
  });
  $('#secList').addEventListener('drop', (e) => {
    const t = dropTarget(e); if (!t) return;
    e.preventDefault();
    if (dragging.kind === 'section') {
      let to = t.si + (t.after ? 1 : 0);
      if (dragging.si < to) to -= 1;
      const [section] = bd.sections.splice(dragging.si, 1);
      bd.sections.splice(to, 0, section);
    } else {
      let to = t.li + (t.after ? 1 : 0);
      if (dragging.si === t.si && dragging.li < to) to -= 1;
      const [lesson] = bd.sections[dragging.si].lessons.splice(dragging.li, 1);
      bd.sections[t.si].lessons.splice(to, 0, lesson);
    }
    dragging = null;
    changed();
  });
  $('#secList').addEventListener('dragend', () => {
    dragging = null;
    clearMarks();
    $('#secList').querySelectorAll('.dragging, [draggable="true"]').forEach((el) => { el.classList.remove('dragging'); el.draggable = false; });
  });
  // Leaving the builder with unsaved changes asks first
  const inBuilder = () => location.hash.startsWith('#/builder');
  document.addEventListener('click', (e) => {
    const link = e.target.closest('a[href^="#/"], [data-go]');
    if (!link || !dirty || !inBuilder() || link.closest('#bdPanel') || link.closest('dialog')) return;
    if (confirm('You have unsaved changes in this course. Leave without saving them?')) { dirty = false; return; }
    e.preventDefault();
    e.stopImmediatePropagation();
  }, true);
  window.addEventListener('beforeunload', (e) => { if (dirty && inBuilder()) { e.preventDefault(); e.returnValue = ''; } });
  $('#addSection').addEventListener('click', () => {
    bd.sections.push({ id: null, title: '', lessons: [{ id: null, type: 'video', title: '', dur: 10 }] });
    dirty = true;
    renderSections(); refreshBuilderSide();
    const inputs = $('#secList').querySelectorAll('[data-f="stitle"]');
    inputs[inputs.length - 1].focus();
  });
  $('#copyInvite').addEventListener('click', () => {
    const link = bd.inviteUrl;
    if (!link) return;
    if (navigator.clipboard) navigator.clipboard.writeText(link).then(() => say('Invite link copied'), () => window.prompt('Copy the invite link:', link));
    else window.prompt('Copy the invite link:', link);
  });
  function checks() {
    const lessons = bd.sections.flatMap((s) => s.lessons).filter((l) => l.title.trim());
    return [
      { ok: bd.title.trim().length >= 5, label: 'Course title added', step: 1, required: true },
      { ok: bd.desc.trim().length >= 30, label: 'Description (30+ characters)', step: 1, required: true },
      { ok: !!(coverFile || bd.cover), label: 'Cover image uploaded', step: 1 },
      { ok: lessons.length >= 3, label: 'At least 3 lessons with titles', step: 2, required: true },
      { ok: lessons.some((l) => l.type === 'quiz'), label: 'Includes at least one quiz', step: 2 },
      { ok: bd.pricing === 'free' || +bd.price > 0, label: 'Pricing set', step: 3, required: true },
    ];
  }
  function refreshBuilderSide() {
    const ls = bd.sections.flatMap((s) => s.lessons);
    const mins = ls.reduce((a, l) => a + (+l.dur || 0), 0);
    const style = S.catStyle[bd.cat] || { icon: 'book', g: ['#0b6470', '#22b8c6'] };
    const look = bd.id ? { icon: bd.icon, g: bd.g } : style;
    const cover = coverPreview && coverFile ? coverPreview : bd.cover;
    const teacher = S.me.owner ? ((S.instructors.find((i) => i.id === +bd.instructor) || {}).name || '') : S.instructorName;
    $('#bdPreview').innerHTML = `<article class="course-card preview-card" style="box-shadow:none">
      ${thumb({ cat: bd.cat, icon: look.icon, g: look.g, cover })}
      <div class="cc-body">
        <h4>${esc(bd.title || 'Your course title')}</h4>
        <p class="muted small">${esc(bd.subtitle || 'Your short description appears here.')}</p>
        <div class="meta"><span>${ic('user')}${esc(teacher)}</span></div>
        <div class="meta"><span>${ic('book')}${ls.length} lessons</span><span>${ic('clock')}${(mins / 60).toFixed(1).replace('.0', '')} h</span><span>${esc(bd.level)}</span><span>${esc(bd.lang)}</span></div>
        <div class="cc-foot"><span class="price ${bd.pricing === 'free' ? 'free' : ''}">${bd.pricing === 'free' ? 'Free' : 'RWF ' + fmt(+bd.price || 0)}</span><span class="btn btn-primary btn-sm" aria-hidden="true">View course</span></div>
      </div></article>`;
    const cs = checks(), done = cs.filter((c) => c.ok).length;
    $('#ckSub').textContent = `${done} of ${cs.length} complete`;
    $('#checklist').innerHTML = cs.map((c) => `<li>${ic(c.ok ? 'checkc' : 'minusc', c.ok ? 'ok' : 'no')}<span>${esc(c.label)}${c.required ? '' : ' <span class="muted small">(recommended)</span>'}</span></li>`).join('');
  }
  async function saveBuilder(status, opts = {}) {
    const missing = checks().filter((c) => c.required && !c.ok);
    if (status === 'published' && missing.length) {
      step = missing[0].step; renderStep();
      $('#bdAlert').innerHTML = `${ic('alert')}<div><b>Finish these before publishing:</b><ul>${missing.map((m) => `<li><button class="link-btn" type="button" data-step-go="${m.step}">${esc(m.label)}</button> <span class="muted">(step ${m.step})</span></li>`).join('')}</ul></div>`;
      $('#bdAlert').classList.remove('hidden');
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return false;
    }
    if (!bd.title.trim()) { step = 1; renderStep(); $('#bTitle').focus(); say('Add a course title to save your draft', false); return false; }
    const payload = {
      title: bd.title, subtitle: bd.subtitle, cat: bd.cat, level: bd.level, lang: bd.lang, desc: bd.desc, instructor: bd.instructor,
      sections: bd.sections.map((s) => ({ id: s.id, title: s.title, lessons: s.lessons.map((l) => ({ id: l.id, type: l.type, title: l.title, dur: l.dur })) })),
      pricing: bd.pricing, price: bd.price, pass: bd.pass, cert: bd.cert, qa: bd.qa, drip: bd.drip, private: bd.private, status,
    };
    const form = new FormData();
    form.append('data', JSON.stringify(payload));
    if (coverFile) form.append('cover', coverFile);
    const btn = opts.quiet ? null : (status === 'published' ? $('#bdPublish') : $('#bdSave'));
    const data = await busy(btn, () => api(bd.id ? `teach/courses/${bd.id}/save/` : 'teach/courses/', { method: 'POST', form }), (m) => {
      $('#bdAlert').innerHTML = `${ic('alert')}<div><b>Not saved.</b> ${esc(m)}</div>`;
      $('#bdAlert').classList.remove('hidden');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
    if (!data) return false;
    const wasNew = !bd.id, keep = step;
    bd = data.course; coverFile = null; dirty = false;
    if (wasNew) history.replaceState(null, '', '#/builder/' + bd.id);
    if (status === 'published') {
      say(bd.private ? `“${bd.title}” is published — share the invite link with your learners` : `“${bd.title}” is published — learners can now see it in Browse Courses`);
      MZ.go('courses');
      return true;
    }
    fillBuilder();
    step = keep; renderStep();
    if (!opts.quiet) say(bd.status === 'published' ? 'Changes saved — learners see them now' : 'Draft saved — learners can’t see it until you publish');
    return true;
  }
  $('#bdAlert').addEventListener('click', (e) => {
    const b = e.target.closest('[data-step-go]'); if (!b) return;
    step = +b.dataset.stepGo; renderStep();
  });
  $('#bdSave').addEventListener('click', () => saveBuilder('draft'));
  $('#bdPublish').addEventListener('click', () => saveBuilder('published'));

  /* ----- Lesson content editor ----- */
  let ce = null;
  async function openContent(id) {
    let data;
    try { data = await api(`teach/lessons/${id}/`); } catch (err) { say(err.message, false); return; }
    ce = data.lesson;
    if (ce.type === 'quiz' && !ce.questions.length) ce.questions.push(blankQuestion());
    drawContent();
  }
  const blankQuestion = () => ({ id: null, text: '', options: ['', '', '', ''], correct: -1, explanation: '' });
  const area = (key, label, value, hint = '', rows = 4) => `<div class="field"><label for="ce-${key}">${label}</label><textarea id="ce-${key}" data-cf="${key}" style="min-height:${rows * 24}px">${esc(value || '')}</textarea>${hint ? `<span class="hint">${hint}</span>` : ''}</div>`;
  function drawContent() {
    const l = ce;
    let html = `<h3>${esc(l.title)}</h3><p class="dlg-sub">${TYPE_LABEL[l.type]} · lesson content</p>`;
    if (l.type === 'video') {
      html += `<div class="field"><label for="ce-videoUrl">Video link</label><input id="ce-videoUrl" data-cf="videoUrl" value="${esc(l.videoUrl || '')}" placeholder="https://www.youtube.com/watch?v=…" /><span class="hint">Paste a YouTube or Vimeo link. Until then learners see a “coming soon” placeholder.</span></div>`;
    }
    if (l.type === 'video' || l.type === 'reading') {
      html += area('points', 'What learners will learn', l.points, 'One point per line. Shown under the lesson.', 3);
      html += area('body', l.type === 'reading' ? 'Reading text' : 'Lesson notes', l.body, 'Leave an empty line between paragraphs. Start lines with “- ” for bullets.', l.type === 'reading' ? 8 : 4);
    }
    if (l.type === 'assignment') {
      html += area('brief', 'Assignment brief', l.brief, 'What learners must hand in and how it is graded.', 5);
      html += `<div class="field" style="max-width:260px"><label for="ce-dueDays">Due (days after enrolling)</label><input id="ce-dueDays" data-cf="dueDays" type="number" min="1" max="365" value="${l.dueDays ?? ''}" placeholder="No deadline" /></div>`;
    }
    if (l.type === 'quiz') {
      html += `<div class="field-row">
        <div class="field"><label for="ce-dueDays">Due (days after enrolling)</label><input id="ce-dueDays" data-cf="dueDays" type="number" min="1" max="365" value="${l.dueDays ?? ''}" placeholder="No deadline" /></div>
        <div class="field"><label for="ce-timeLimit">Time limit (minutes)</label><input id="ce-timeLimit" data-cf="timeLimit" type="number" min="1" max="180" value="${l.timeLimit}" /></div>
      </div>
      <p class="qe-hint">Pass mark ${l.passMark}% (set for the whole course in Pricing &amp; settings). Learners see the correct answers only after they pass.</p>
      <div class="dlg-section">Questions</div>
      <div class="qe-list">${l.questions.map((q, i) => `<div class="qe-card" data-qi="${i}">
        <button class="icon-del" type="button" data-del-q="${i}" aria-label="Delete question ${i + 1}">${ic('trash')}</button>
        <div class="field"><label for="qt${i}">Question ${i + 1}</label><textarea id="qt${i}" data-qf="text" maxlength="300" style="min-height:56px">${esc(q.text)}</textarea></div>
        <div class="qe-hint">Type the answers and select the correct one.</div>
        <div class="qe-opts">${[0, 1, 2, 3].map((j) => `<div class="qe-opt"><input type="radio" name="qc${i}" value="${j}" ${q.correct === j ? 'checked' : ''} aria-label="Answer ${j + 1} is correct" /><input class="input" data-qo="${j}" maxlength="200" value="${esc(q.options[j] || '')}" placeholder="Answer ${j + 1}${j > 1 ? ' (optional)' : ''}" aria-label="Answer ${j + 1}" /></div>`).join('')}</div>
        <div class="field" style="margin-bottom:0"><label for="qx${i}">Explanation (shown after passing)</label><input id="qx${i}" data-qf="explanation" maxlength="300" value="${esc(q.explanation || '')}" /></div>
      </div>`).join('')}</div>
      <button class="btn btn-outline btn-sm" type="button" id="addQ">${ic('plus')}Add question</button>`;
    }
    html += `<div class="dlg-section">Downloads</div>
      ${l.resources.length ? `<div class="res-list">${l.resources.map((r) => `<div class="res-row"><span class="row-ico t-blue">${ic('file')}</span><span class="grow"><b>${esc(r.name)}</b><small>${esc(r.size)}</small></span>
        <a class="btn btn-ghost btn-xs" href="${esc(r.url)}" target="_blank" rel="noopener">${ic('eye')}Open</a><button class="icon-del" type="button" data-del-r="${r.id}" aria-label="Delete ${esc(r.name)}">${ic('trash')}</button></div>`).join('')}</div>` : '<p class="muted small" style="margin-bottom:10px">No downloads yet. Add slides, worksheets or sample files.</p>'}
      <div class="upload-row"><input type="file" id="ce-file" accept=".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv,.png,.jpg,.jpeg,.zip,.py,.html,.css,.js" aria-label="File to upload" /><button class="btn btn-ghost btn-sm" type="button" id="ce-upload">${ic('upload')}Upload</button></div>
      <p class="small hidden" id="ceErr" style="color:var(--bad);margin-top:12px"></p>
      <div class="dlg-actions"><button class="btn btn-ghost" data-close>Cancel</button><button class="btn btn-primary" id="ceSave">${ic('check')}Save content</button></div>`;
    MZ.openDialog(html, { cls: 'wide', noFocus: true });
    const dlg = MZ.dialog;
    const add = dlg.querySelector('#addQ');
    if (add) add.addEventListener('click', () => {
      collectContent(); ce.questions.push(blankQuestion()); drawContent();
      const boxes = MZ.dialog.querySelectorAll('[data-qf="text"]'); boxes[boxes.length - 1].focus();
    });
    dlg.querySelectorAll('[data-del-q]').forEach((b) => b.addEventListener('click', () => {
      collectContent(); ce.questions.splice(+b.dataset.delQ, 1); drawContent();
    }));
    dlg.querySelectorAll('[data-del-r]').forEach((b) => b.addEventListener('click', async () => {
      collectContent();
      const data = await busy(b, () => api(`teach/resources/${b.dataset.delR}/delete/`, { method: 'POST' }), (m) => showErr('#ceErr', m));
      if (data) { ce.resources = data.lesson.resources; drawContent(); }
    }));
    dlg.querySelector('#ce-upload').addEventListener('click', async (e) => {
      const file = dlg.querySelector('#ce-file').files[0];
      if (!file) return showErr('#ceErr', 'Choose a file to upload first.');
      if (file.size > 20 * 1024 * 1024) return showErr('#ceErr', 'The file is larger than 20 MB.');
      collectContent();
      const form = new FormData(); form.append('file', file);
      const data = await busy(e.currentTarget, () => api(`teach/lessons/${ce.id}/resources/`, { method: 'POST', form }), (m) => showErr('#ceErr', m));
      if (data) { ce.resources = data.lesson.resources; drawContent(); }
    });
    dlg.querySelector('#ceSave').addEventListener('click', async (e) => {
      collectContent();
      const btn = e.currentTarget;
      const body = { videoUrl: ce.videoUrl, points: ce.points, body: ce.body, brief: ce.brief, dueDays: ce.dueDays, timeLimit: ce.timeLimit, questions: ce.questions };
      const data = await busy(btn, () => api(`teach/lessons/${ce.id}/`, { method: 'POST', body }), (m) => showErr('#ceErr', m));
      if (!data) return;
      MZ.closeDialog();
      if (bd && data.course && bd.id === data.course.id) { const keep = step; bd = data.course; fillBuilder(); step = keep; renderStep(); }
      say('Lesson content saved');
    });
  }
  function collectContent() {
    const dlg = MZ.dialog;
    dlg.querySelectorAll('[data-cf]').forEach((el) => { ce[el.dataset.cf] = el.value; });
    if (ce.type !== 'quiz') return;
    ce.questions = [...dlg.querySelectorAll('.qe-card')].map((card, i) => {
      const checked = card.querySelector('input[type=radio]:checked');
      return {
        id: (ce.questions[i] || {}).id || null,
        text: card.querySelector('[data-qf="text"]').value,
        explanation: card.querySelector('[data-qf="explanation"]').value,
        options: [0, 1, 2, 3].map((j) => card.querySelector(`[data-qo="${j}"]`).value),
        correct: checked ? +checked.value : -1,
      };
    });
  }

  /* ================= LEARNERS ================= */
  const lf = { q: '', course: 'all', status: 'all' };
  $('#lSearch').addEventListener('input', (e) => { lf.q = e.target.value; renderLearners(); });
  $('#lCourse').addEventListener('change', (e) => { lf.course = e.target.value; renderLearners(); });
  $('#lStatus').addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; setStatusFilter(b.dataset.f); renderLearners(); });
  function setStatusFilter(f) { lf.status = f; $('#lStatus').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x.dataset.f === f)); }
  $('#topSearch').addEventListener('submit', (e) => { e.preventDefault(); lf.q = $('#topSearchInput').value; $('#lSearch').value = lf.q; MZ.go('learners'); });
  function renderLearners() {
    $('#lCourse').innerHTML = '<option value="all">All courses</option>' + withLearners().map((c) => `<option value="${c.id}" ${lf.course === String(c.id) ? 'selected' : ''}>${esc(c.title)}</option>`).join('');
    const counts = { ontrack: 0, risk: 0, inactive: 0, done: 0 };
    LEARNERS.forEach((l) => counts[l.status]++);
    $('#learnerStats').innerHTML = [
      { label: 'On track', value: counts.ontrack, icon: 'checkc', t: 't-green', note: 'Active and progressing' },
      { label: 'At risk', value: counts.risk, icon: 'alert', t: 't-orange', note: 'Quiz under 60% or away 7+ days' },
      { label: 'Inactive', value: counts.inactive, icon: 'minusc', t: 't-blue', note: 'No activity for 21+ days' },
      { label: 'Completed', value: counts.done, icon: 'award', t: 't-purple', note: 'Finished their course' },
    ].map(statTile).join('');
    const q = lf.q.trim().toLowerCase();
    const list = LEARNERS.filter((l) => (lf.course === 'all' || String(l.course) === lf.course) && (lf.status === 'all' || l.status === lf.status) && (!q || l.name.toLowerCase().includes(q)));
    $('#exportCsv').href = `${CFG.csv}?course=${encodeURIComponent(lf.course)}&status=${encodeURIComponent(lf.status)}&q=${encodeURIComponent(lf.q)}`;
    $('#learnerRows').innerHTML = list.map((l) => `<tr class="clickable" data-learner="${l.id}" tabindex="0">
        <td><div class="cell-main">${avatar(l.name)}<span><b>${esc(l.name)}</b><small>Joined ${esc(l.joined)}</small></span></div></td>
        <td class="muted">${esc((byId(l.course) || {}).title || '')}</td>
        <td><div class="meter-row">${meter(l.progress, 'thin')}<span class="pct">${l.progress}%</span></div></td>
        <td class="num">${l.quiz === null ? '<span class="muted">—</span>' : l.quiz + '%'}</td>
        <td class="nowrap">${lastActive(l.last)}</td>
        <td>${statusHtml(l.status)}</td>
        <td class="num"><button class="btn btn-ghost btn-xs" data-msg="${l.id}" aria-label="Message ${esc(l.name)}">${ic('message')}</button></td></tr>`).join('')
      || `<tr><td colspan="7"><div class="empty">${ic('users')}<b>No learners found</b>${LEARNERS.length ? 'Try a different search or filter.' : 'Learners appear here when they enroll in your courses.'}</div></td></tr>`;
  }
  const learner = (id) => LEARNERS.find((l) => l.id === +id);
  document.addEventListener('click', (e) => {
    const m = e.target.closest('[data-msg]');
    if (m) { e.stopPropagation(); const l = learner(m.dataset.msg); if (l) openMessage(l); return; }
    const r = e.target.closest('[data-learner]');
    if (r) { const l = learner(r.dataset.learner); if (l) openLearner(l); }
  });
  document.addEventListener('keydown', (e) => {
    const r = e.target.closest && e.target.closest('[data-learner]');
    if (r && e.key === 'Enter') { const l = learner(r.dataset.learner); if (l) openLearner(l); }
  });
  function openLearner(l) {
    const c = byId(l.course) || { title: '' };
    MZ.openDialog(`
      <div class="ld-head">${avatar(l.name, 'lg')}<div><b>${esc(l.name)}</b><span class="muted">${esc(c.title)}</span><div style="margin-top:6px">${statusHtml(l.status)}</div></div></div>
      <div class="mini-stats">
        <div><small>Progress</small><b>${l.progress}%</b></div>
        <div><small>Lessons completed</small><b>${l.lessonsDone} / ${l.lessonsTotal}</b></div>
        <div><small>Quiz average</small><b>${l.quiz === null ? '—' : l.quiz + '%'}</b></div>
        <div><small>Last active</small><b style="font-size:17px">${lastActive(l.last)}</b></div>
      </div>
      <div class="meter-row">${meter(l.progress)}<span class="pct">${l.progress}%</span></div>
      <h4>Quiz results</h4>
      ${!l.quizzes.length ? '<p class="muted">No quizzes taken yet.</p>' : `<table class="tbl compact"><tbody>${l.quizzes.map((qz) => `<tr><td>${esc(qz.title)}</td><td class="num"><b class="ink">${qz.score}%</b></td><td class="num">${qz.passed ? `<span class="badge good">${ic('check')}Passed</span>` : `<span class="badge bad">${ic('close')}Retake</span>`}</td></tr>`).join('')}</tbody></table>`}
      <h4>Enrolled</h4><p class="muted">${esc(l.joinedFull)}${l.email ? ' · ' + esc(l.email) : ''}</p>
      <p class="small hidden" id="ldErr" style="color:var(--bad);margin-top:10px"></p>
      <div class="dlg-actions" style="justify-content:flex-start">
        <button class="btn btn-primary" id="ldMsg">${ic('message')}Send message</button>
        ${['risk', 'inactive'].includes(l.status) ? `<button class="btn btn-ghost" id="ldRemind">${ic('bell')}Send reminder</button>` : ''}
      </div>`, { cls: 'drawer', noFocus: true });
    $('#ldMsg').addEventListener('click', () => openMessage(l));
    const remind = $('#ldRemind');
    if (remind) remind.addEventListener('click', async () => {
      const data = await busy(remind, () => api(`teach/learners/${l.id}/remind/`, { method: 'POST' }), (m) => showErr('#ldErr', m));
      if (data) { remind.innerHTML = ic('check') + 'Reminder sent'; remind.disabled = true; }
    });
  }
  function openMessage(l) {
    MZ.openDialog(`<h3>Message ${esc(l.name)}</h3><p class="dlg-sub">${esc((byId(l.course) || {}).title || '')} · sent to their dashboard and by email</p>
      <div class="field"><label for="msgBody">Message</label><textarea id="msgBody" maxlength="4000">Hi ${esc(l.name.split(' ')[0])}, </textarea></div>
      <p class="small hidden" id="msgErr" style="color:var(--bad)"></p>
      <div class="dlg-actions"><button class="btn btn-ghost" data-close>Cancel</button><button class="btn btn-primary" id="msgSend">${ic('send')}Send</button></div>`);
    $('#msgSend').addEventListener('click', async () => {
      const body = $('#msgBody').value.trim();
      if (body.length < 3) return showErr('#msgErr', 'Write your message first.');
      const data = await busy($('#msgSend'), () => api(`teach/learners/${l.id}/message/`, { method: 'POST', body: { body } }), (m) => showErr('#msgErr', m));
      if (!data) return;
      MZ.closeDialog();
      say(`Message sent to ${l.name}`);
    });
  }

  /* ================= GRADING ================= */
  let gradeFilter = 'todo', curId = null;
  $('#gradeFilter').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    gradeFilter = b.dataset.f;
    $('#gradeFilter').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
    renderGrading();
  });
  const courseTitle = (id) => (byId(id) || {}).title || '';
  function renderGrading() {
    if (gradeFilter === 'done') {
      $('#subList').innerHTML = GRADED.length ? GRADED.map((g) => `<div class="sub-item">${avatar(g.learner, 'sm')}<div class="grow"><b>${esc(g.learner)}</b><small>${esc(g.title)} · ${esc(g.when)}</small></div><b class="ink num">${g.score}%</b></div>`).join('')
        : `<div class="empty">${ic('clipboard')}<b>Nothing graded yet</b></div>`;
      $('#gradePanel').innerHTML = `<div class="empty">${ic('checkc')}<b>${plural(GRADED.length, 'assignment')} recently graded</b>Feedback has been sent to these learners.</div>`;
      return;
    }
    if (!SUBMISSIONS.length) {
      $('#subList').innerHTML = `<div class="empty">${ic('checkc')}<b>Queue empty</b></div>`;
      $('#gradePanel').innerHTML = `<div class="empty">${ic('award')}<b>All submissions graded</b>Great job — nothing left to review.</div>`;
      return;
    }
    let s = SUBMISSIONS.find((x) => x.id === curId);
    if (!s) { s = SUBMISSIONS[0]; curId = s.id; }
    $('#subList').innerHTML = `<p class="muted small" style="padding:4px 8px 8px">${SUBMISSIONS.length} waiting for a grade · newest first</p>` + SUBMISSIONS.map((x) => `
      <button class="sub-item ${x.id === curId ? 'on' : ''}" data-sub="${x.id}">${avatar(x.learner, 'sm')}
        <span class="grow"><b>${esc(x.learner)}</b><small>${esc(x.title.replace(/^(Assignment|Final project): /, ''))} · ${esc(courseTitle(x.course))}</small></span>
        <span class="muted small nowrap">${esc(x.when)}</span></button>`).join('');
    $('#gradePanel').innerHTML = `
      <div class="sub-head">${avatar(s.learner, 'lg')}<div class="grow"><b>${esc(s.title)}</b><span class="muted">${esc(s.learner)} · ${esc(courseTitle(s.course))} · submitted ${esc(s.when)}</span></div>
        ${s.late ? `<span class="badge warn">${ic('clock')}Submitted late</span>` : `<span class="badge good">${ic('check')}On time</span>`}</div>
      <div class="excerpt">${s.text ? esc(s.text) : '<span class="muted">No comment — see the attached file.</span>'}</div>
      ${s.file ? `<div class="attach"><span class="row-ico t-blue">${ic('file')}</span><span class="grow"><b>${esc(s.file)}</b><small class="muted">${esc(s.size)}</small></span>
        <a class="btn btn-ghost btn-sm" href="${esc(s.fileUrl)}" target="_blank" rel="noopener">${ic('eye')}Open</a></div>` : '<p class="muted small">No file attached — the learner answered in the comment.</p>'}
      <h3 class="ink" style="font-size:16px;margin-top:22px">Rubric</h3>
      <div class="rubric">${S.rubric.map((r, i) => `<div class="rub-row"><span class="label">${esc(r)}</span><input type="range" min="0" max="25" value="20" data-r="${i}" aria-label="${esc(r)} score" /><input class="input" type="number" min="0" max="25" value="20" data-rn="${i}" aria-label="${esc(r)} points (out of 25)" /></div>`).join('')}</div>
      <div class="total-box"><span><span class="muted small">Total score</span><br><span class="big" id="gTotal">80</span><span class="muted"> / 100</span></span><span id="gVerdict"></span></div>
      <div class="field" style="margin-top:16px"><label for="gFeedback">Feedback for ${esc(s.learner.split(' ')[0])}</label><textarea id="gFeedback" maxlength="4000" placeholder="What went well, and what could be improved?"></textarea></div>
      <div class="chips" id="quickFb" style="margin-top:-6px">
        <button class="chip">Great work — very practical!</button><button class="chip">Good effort — see my comments.</button><button class="chip">Add more real examples.</button>
      </div>
      <div class="dlg-actions">
        <button class="btn btn-ghost" id="gResubmit">${ic('reply')}Ask to resubmit</button>
        <button class="btn btn-primary" id="gSend">${ic('send')}Send grade</button>
      </div>`;
    updateTotal();
  }
  const rubricScores = () => [...document.querySelectorAll('[data-rn]')].map((el) => Math.max(0, Math.min(25, +el.value || 0)));
  function updateTotal() {
    const total = rubricScores().reduce((a, v) => a + v, 0);
    $('#gTotal').textContent = total;
    $('#gVerdict').innerHTML = total >= 70 ? `<span class="badge good">${ic('checkc')}Pass</span>` : `<span class="badge bad">${ic('xc')}Below pass mark (70)</span>`;
    return total;
  }
  $('#gradePanel').addEventListener('input', (e) => {
    const r = e.target.dataset.r, rn = e.target.dataset.rn;
    if (r !== undefined) document.querySelector(`[data-rn="${r}"]`).value = e.target.value;
    if (rn !== undefined) document.querySelector(`[data-r="${rn}"]`).value = e.target.value;
    if (r !== undefined || rn !== undefined) updateTotal();
  });
  $('#gradePanel').addEventListener('click', async (e) => {
    const chip = e.target.closest('#quickFb .chip');
    if (chip) { const t = $('#gFeedback'); t.value = (t.value ? t.value.trim() + ' ' : '') + chip.textContent; t.focus(); return; }
    const send = e.target.closest('#gSend'), resub = e.target.closest('#gResubmit');
    if (!send && !resub) return;
    const s = SUBMISSIONS.find((x) => x.id === curId), idx = SUBMISSIONS.indexOf(s), feedback = $('#gFeedback').value.trim();
    if (resub && !feedback) { say('Write what should be improved in the feedback box first', false); return $('#gFeedback').focus(); }
    const score = updateTotal();
    const data = await busy(send || resub, () => send
      ? api(`teach/submissions/${s.id}/grade/`, { method: 'POST', body: { rubric: rubricScores(), feedback } })
      : api(`teach/submissions/${s.id}/resubmit/`, { method: 'POST', body: { feedback } }));
    if (!data) return;
    curId = (SUBMISSIONS[idx] || SUBMISSIONS[0] || {}).id || null;
    say(send ? `Grade sent to ${s.learner}: ${score}/100` : `Resubmission requested from ${s.learner}`);
    renderGrading();
  });
  $('#subList').addEventListener('click', (e) => {
    const b = e.target.closest('[data-sub]'); if (!b) return;
    curId = +b.dataset.sub;
    renderGrading();
    if (window.innerWidth < 1100) $('#gradePanel').scrollIntoView({ behavior: 'smooth' });
  });

  /* ================= ANALYTICS ================= */
  let aCourse = null;
  const noData = [{ label: 'L1', full: 'No lessons yet', value: 0 }];
  const dropChart = MZ.lineChart($('#dropChart'), { data: noData, height: 240, max: 100, label: 'Share of learners reaching each lesson', valueFmt: (v) => v + '% of learners', tickFmt: (v) => v + '%', endFmt: (v) => v + '%', xName: 'Lesson', yName: 'Learners reaching it' });
  const distChart = MZ.columnChart($('#distChart'), { data: [], height: 240, label: 'Quiz score distribution', valueFmt: (v) => plural(v, 'learner'), tickFmt: (v) => fmt(v), xName: 'Score range (%)', yName: 'Learners' });
  const complChart = MZ.barList($('#complChart'), { data: [], max: 100, track: true, label: 'Completion rate by course', valueFmt: (v) => v + '%', xName: 'Course', yName: 'Completion rate',
    tipFmt: (d) => `${d.value}% of ${plural((byId(d.id) || {}).learners || 0, 'learner')} finished` });
  $('#aCourse').addEventListener('change', (e) => MZ.go('analytics/' + e.target.value));
  function renderAnalytics(id) {
    const list = withLearners();
    if (!list.length) {
      $('#aCourse').innerHTML = '';
      $('#aStats').innerHTML = `<div class="card empty" style="grid-column:1/-1">${ic('chart')}<b>No results yet</b>Publish a course: results appear as learners study.</div>`;
      $('#quizRows').innerHTML = ''; $('#quizSub').textContent = '';
      dropChart.update({ data: noData }); distChart.update({ data: [] }); complChart.update({ data: [] });
      return;
    }
    if (id && list.some((c) => c.id === +id)) aCourse = +id;
    else if (!list.some((c) => c.id === aCourse)) aCourse = [...list].sort((a, b) => b.learners - a.learners)[0].id;
    const c = byId(aCourse);
    $('#aCourse').innerHTML = list.map((x) => `<option value="${x.id}" ${x.id === aCourse ? 'selected' : ''}>${esc(x.title)}</option>`).join('');
    $('#aStats').innerHTML = [
      { label: 'Enrolled learners', value: fmt(c.learners), icon: 'users', t: 't-blue', note: c.reviews ? `${plural(c.reviews, 'review')} · ${c.rating}★` : 'No reviews yet' },
      { label: 'Completion rate', value: c.completion + '%', icon: 'target', t: 't-green', note: `${fmt(Math.round((c.learners * c.completion) / 100))} finished` },
      { label: 'Average quiz score', value: c.quizAvg == null ? '—' : c.quizAvg + '%', icon: 'quiz', t: 't-purple', note: 'Best attempt per quiz' },
      { label: 'Certificates issued', value: fmt(c.certs), icon: 'award', t: 't-orange', note: c.certificate ? 'Verified online' : 'Certificates are off' },
    ].map(statTile).join('');
    complChart.update({ data: list.map((x) => ({ id: x.id, label: x.title, value: x.completion })) });
    $('#quizSub').textContent = `${c.title} · loading…`;
    api(`teach/courses/${aCourse}/analytics/`).then((d) => {
      if (d.id !== aCourse) return;
      dropChart.update({ data: d.drop.length ? d.drop : noData });
      distChart.update({ data: d.dist.map((v, i) => ({ label: d.buckets[i], full: `Score ${d.buckets[i]}%`, value: v })) });
      $('#quizSub').textContent = `${c.title} · ${plural(d.quizzes.length, 'quiz')}`.replace('quizs', 'quizzes');
      $('#quizRows').innerHTML = d.quizzes.map(([name, att, avg, pass]) => `<tr>
        <td><div class="cell-main"><span class="row-ico t-purple">${ic('quiz')}</span><b>${esc(name)}</b></div></td>
        <td class="num">${fmt(att)}</td><td class="num">${avg == null ? '—' : avg + '%'}</td>
        <td><div class="meter-row">${meter(pass, 'thin')}<span class="pct">${pass}%</span></div></td></tr>`).join('')
        || `<tr><td colspan="4"><div class="empty">${ic('quiz')}<b>No quizzes in this course</b></div></td></tr>`;
    }).catch((err) => say(err.message, false));
  }

  /* ================= MESSAGES ================= */
  const reachOf = (v) => (v === 'all' ? withLearners().reduce((a, c) => a + c.learners, 0) : (byId(v) || {}).learners || 0);
  function renderAnnounce() {
    $('#anCourse').innerHTML = `<option value="all">All my learners (${fmt(reachOf('all'))})</option>` +
      withLearners().map((c) => `<option value="${c.id}">${esc(c.title)} (${fmt(c.learners)})</option>`).join('');
    updateSendLabel();
    $('#anList').innerHTML = ANNOUNCEMENTS.length ? ANNOUNCEMENTS.map((a) => `<div class="list-row"><span class="row-ico t-blue">${ic('megaphone')}</span>
      <div class="grow"><b>${esc(a.subject)}</b><small>${a.course === 'all' ? 'All my learners' : esc(courseTitle(a.course))} · ${esc(a.when)}</small></div>
      <span class="muted small nowrap">${fmt(a.reach)} reached</span></div>`).join('')
      : `<div class="empty">${ic('megaphone')}<b>No announcements yet</b>Your announcements appear here.</div>`;
  }
  function updateSendLabel() { $('#anSendLabel').textContent = `Send to ${plural(reachOf($('#anCourse').value), 'learner')}`; }
  $('#anCourse').addEventListener('change', updateSendLabel);
  $('#anSend').addEventListener('click', async () => {
    const subject = $('#anSubject').value.trim(), body = $('#anBody').value.trim();
    if (!subject || !body) { say('Add a subject and a message first', false); (subject ? $('#anBody') : $('#anSubject')).focus(); return; }
    const data = await busy($('#anSend'), () => api('teach/announcements/', { method: 'POST', body: { course: $('#anCourse').value, subject, body, email: $('#anEmail').checked } }));
    if (!data) return;
    $('#anSubject').value = ''; $('#anBody').value = '';
    say(`Announcement sent to ${plural(data.reach, 'learner')}`);
    renderAnnounce();
  });
  let qaFilter = 'open';
  $('#qaFilter').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    qaFilter = b.dataset.f;
    $('#qaFilter').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
    renderQA();
  });
  function renderQA() {
    const list = QUESTIONS.filter((q) => (qaFilter === 'open' ? !q.a : !!q.a));
    $('#qaList').innerHTML = list.map((q) => `<div class="q-item" data-qid="${q.id}">
      <div class="who">${avatar(q.who, 'sm')}<span><b>${esc(q.who)}</b><small>${esc(courseTitle(q.course))} · ${esc(q.lesson)} · ${esc(q.when)}</small></span></div>
      <p>${esc(q.q)}</p>
      ${q.a ? `<div class="answer"><b class="ink">Your answer</b><p style="margin-top:4px">${esc(q.a)}</p></div>`
            : `<div class="field" style="margin:12px 0 8px"><label class="sr-only" for="rep${q.id}">Your reply</label><textarea id="rep${q.id}" maxlength="4000" placeholder="Write your answer…" style="min-height:70px"></textarea></div>
               <button class="btn btn-primary btn-sm" data-reply="${q.id}">${ic('send')}Reply</button>`}
    </div>`).join('') || `<div class="empty">${ic('checkc')}<b>${qaFilter === 'open' ? 'No unanswered questions' : 'No answers yet'}</b>${qaFilter === 'open' ? 'You are all caught up.' : ''}</div>`;
  }
  $('#qaList').addEventListener('click', async (e) => {
    const b = e.target.closest('[data-reply]'); if (!b) return;
    const q = QUESTIONS.find((x) => x.id === +b.dataset.reply), t = document.getElementById('rep' + q.id);
    if (!t.value.trim()) return t.focus();
    const data = await busy(b, () => api(`teach/questions/${q.id}/answer/`, { method: 'POST', body: { answer: t.value.trim() } }));
    if (!data) return;
    say(`Reply posted — ${q.who.split(' ')[0]} has been notified`);
    renderQA();
  });

  /* ================= ACCOUNT ================= */
  $('#openProfile').addEventListener('click', () => {
    const me = S.me;
    MZ.openDialog(`<h3>My profile</h3><p class="dlg-sub">Your name is shown to learners${me.owner ? '' : ' on your courses'}.</p>
      <div class="field-row">
        <div class="field"><label for="pfFirst">First name</label><input id="pfFirst" autocomplete="given-name" maxlength="60" value="${esc(me.firstName)}" /></div>
        <div class="field"><label for="pfLast">Last name</label><input id="pfLast" autocomplete="family-name" maxlength="60" value="${esc(me.lastName)}" /></div>
      </div>
      <div class="field"><label for="pfEmail">Email</label><input id="pfEmail" type="email" autocomplete="email" value="${esc(me.email)}" /></div>
      <p class="small hidden" id="pfErr" style="color:var(--bad)"></p>
      <div class="dlg-actions"><button class="btn btn-ghost" data-close>Cancel</button><button class="btn btn-primary" id="pfSave">${ic('check')}Save changes</button></div>`);
    $('#pfSave').addEventListener('click', async () => {
      const body = { first_name: $('#pfFirst').value.trim(), last_name: $('#pfLast').value.trim(), email: $('#pfEmail').value.trim() };
      if (!body.first_name || !body.last_name || !body.email) return showErr('#pfErr', 'Fill in your first name, last name and email.');
      const data = await busy($('#pfSave'), () => api('profile/', { method: 'POST', body }), (m) => showErr('#pfErr', m));
      if (!data) return;
      const name = `${body.first_name} ${body.last_name}`;
      Object.assign(S.me, { firstName: body.first_name, lastName: body.last_name, email: body.email, name, first: body.first_name });
      $('#userName').textContent = name;
      $('#userInitials').textContent = (body.first_name[0] + body.last_name[0]).toUpperCase();
      $('#heroName').textContent = body.first_name;
      MZ.closeDialog();
      say('Profile saved');
    });
  });
  const payoutsBtn = $('#openPayouts');
  if (payoutsBtn) payoutsBtn.addEventListener('click', () => {
    MZ.openDialog(`<h3>Payouts</h3><p class="dlg-sub">Where ${esc(S.me.owner ? 'instructors' : 'you')} receive course earnings.</p>
      <div class="field"><label for="poNumber">Mobile Money number</label><input id="poNumber" inputmode="tel" maxlength="40" value="${esc(S.me.payoutNumber)}" placeholder="07…" /></div>
      <div class="field"><label for="poName">Name on the account</label><input id="poName" maxlength="100" value="${esc(S.me.payoutName)}" /></div>
      <p class="small hidden" id="poErr" style="color:var(--bad)"></p>
      <div class="dlg-actions"><button class="btn btn-ghost" data-close>Cancel</button><button class="btn btn-primary" id="poSave">${ic('check')}Save</button></div>`);
    $('#poSave').addEventListener('click', async () => {
      const body = { number: $('#poNumber').value.trim(), name: $('#poName').value.trim() };
      const data = await busy($('#poSave'), () => api('teach/payouts/', { method: 'POST', body }), (m) => showErr('#poErr', m));
      if (!data) return;
      MZ.closeDialog();
      say('Payout details saved');
    });
  });

  /* ================= ROUTES ================= */
  MZ.onRoute((name, params) => {
    if (name === 'overview') renderOverview();
    else if (name === 'courses') renderCourses();
    else if (name === 'builder') loadBuilder(params[0]);
    else if (name === 'learners') { if (params[0]) setStatusFilter(params[0]); renderLearners(); }
    else if (name === 'grading') renderGrading();
    else if (name === 'analytics') renderAnalytics(params[0]);
    else if (name === 'messages') { renderAnnounce(); renderQA(); }
  });
  updateNav();
  renderNotifs();
  MZ.startRouter('overview');
})();
