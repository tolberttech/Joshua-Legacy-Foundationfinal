/* The "Ask Joshua Legacy Foundation" box. The key is not here: questions go to our own small server, which holds it. */
(function () {
  'use strict';
  var box = document.getElementById('grandpa');
  if (!box) return;
  var $ = function (q) { return box.querySelector(q); };
  var open = $('.gp-open'), panel = $('.gp-panel'), log = $('.gp-log'), form = $('form'), text = $('textarea'), send = $('.gp-send'), fresh = $('.gp-new'), down = $('.gp-down'), left = $('.gp-left');
  var first = log.innerHTML, talk = [], busy = false, round = 0, cancel = null;
  var SITE = 'https://joshualegacyfoundation.org', LIMIT = 800;
  var small = window.matchMedia('(max-width: 560px), (max-height: 520px)'); // the chat fills the screen
  box.hidden = false;
  panel.tabIndex = -1;

  /* The chat stays in this browser tab, so that it is still there on the next page. */
  function keep() { try { sessionStorage.setItem('ask-chat', JSON.stringify({ talk: talk, open: !panel.hidden })); } catch (e) { /* private mode */ } }
  function kept() { try { return JSON.parse(sessionStorage.getItem('ask-chat')) || {}; } catch (e) { return {}; } }

  /* Open and close. On a phone the chat covers the page, so the page behind it is switched off and the phone's Back button closes the chat. */
  function fill() {
    var full = small.matches && !panel.hidden, view = window.visualViewport;
    document.documentElement.classList.toggle('gp-full', full);
    [].forEach.call(document.body.children, function (n) { if (n !== box) n.inert = full; });
    panel.style.height = full && view ? view.height + 'px' : ''; // leaves room for the keyboard
    panel.style.top = full && view ? view.offsetTop + 'px' : '';
  }
  function show(on, quiet) {
    panel.hidden = !on; open.hidden = on;
    open.setAttribute('aria-expanded', String(on));
    fill();
    /* On a phone the keyboard would hide the chat, so it waits for a tap on the box. */
    if (!quiet) (on ? (window.matchMedia('(hover: hover)').matches ? text : panel) : open).focus({ preventScroll: true });
    if (on && talk.length) newest();
    keep();
  }
  function shut() { if (history.state && history.state.ask) history.back(); else show(false); }
  open.onclick = function () {
    if (small.matches) history.pushState({ ask: true }, '');
    show(true);
  };
  $('.gp-close').onclick = shut;
  panel.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.stopPropagation(); shut(); } });
  window.addEventListener('popstate', function () { if (!panel.hidden && small.matches) show(false); });
  if (history.state && history.state.ask) history.replaceState(null, ''); // the page was loaded again
  small.addEventListener('change', fill);
  if (window.visualViewport) ['resize', 'scroll'].forEach(function (n) { window.visualViewport.addEventListener(n, fill); });
  window.addEventListener('scroll', function () { open.classList.toggle('small', window.scrollY > 400); }, { passive: true });

  /* Answers are shown as plain text with simple lists. Only addresses on this website become links, with the name of the page. */
  var names = {};
  document.querySelectorAll('.foot-links a[href]').forEach(function (a) { if (a.origin === location.origin) names[a.pathname] = a.textContent; });
  function words(node, line) {
    line.replace(/\*\*/g, '').split(/(https:\/\/(?:www\.)?joshualegacyfoundation\.org(?:\/(?:[\w-]+(?:\.html)?)?)?)/).forEach(function (part, i) {
      if (!(i % 2)) return node.append(part);
      var a = document.createElement('a'), path = part.replace(/^https:\/\/[^/]+/, '').replace(/\.html$/, '') || '/';
      a.href = path; a.textContent = names[path] || part.replace(/^https:\/\/(www\.)?/, '');
      node.append(a);
    });
  }
  function add(who, said) {
    var box_ = document.createElement(who === 'you' ? 'p' : 'div'), list = null;
    box_.className = who;
    if (who === 'you') box_.textContent = said;
    else said.split(/\n/).forEach(function (line) {
      var item = line.match(/^\s*(?:([-•*])|(\d{1,2})[.)])\s+(.+)/);
      if (!line.trim()) return;
      var kind = item && (item[1] ? 'UL' : 'OL');
      if (item && !(list && list.tagName === kind)) { list = document.createElement(kind); if (item[2]) list.start = +item[2]; box_.append(list); }
      if (!item) list = null;
      var n = document.createElement(item ? 'li' : 'p');
      words(n, item ? item[3] : line.replace(/^#+ /, ''));
      (item ? list : box_).append(n);
    });
    log.append(box_);
    return box_;
  }
  function newest() { log.scrollTop = log.scrollHeight; }
  log.onscroll = function () { down.hidden = log.scrollHeight - log.scrollTop - log.clientHeight < 120; };
  down.onclick = function () { newest(); log.focus({ preventScroll: true }); };

  /* Moving dots, and words that change, so that a slow answer does not look stuck. */
  function waiting() {
    var n = add('them', ''), dots = document.createElement('span'), now = document.createElement('span');
    n.classList.add('gp-wait');
    dots.className = 'gp-dots'; dots.setAttribute('aria-hidden', 'true');
    for (var i = 0; i < 3; i++) dots.append(document.createElement('i'));
    now.textContent = 'Thinking…';
    n.append(dots, now);
    newest();
    var timers = [[5000, 'Writing your answer…'], [13000, 'Almost there…'], [25000, 'Still working. Thank you for waiting.']].map(function (x) { return setTimeout(function () { now.textContent = x[1]; }, x[0]); });
    return function () { timers.forEach(clearTimeout); n.remove(); };
  }

  /* The round button sends, and stops an answer that is on its way. */
  function paint() {
    var size = text.value.length;
    send.classList.toggle('stop', busy);
    send.setAttribute('aria-label', busy ? 'Stop' : 'Send');
    send.disabled = !busy && !text.value.trim();
    left.textContent = size >= LIMIT ? 'That is the longest question you can send.' : '';
    text.style.height = '44px';
    text.style.height = Math.min(128, Math.max(44, text.scrollHeight)) + 'px';
  }
  function finish() { busy = false; cancel = null; paint(); }

  function ask(question) {
    question = question.trim().slice(0, LIMIT);
    if (!question || busy) return;
    busy = true; text.value = ''; paint(); fresh.hidden = false;
    if (!window.matchMedia('(hover: hover)').matches) text.blur(); // puts the keyboard away, so the answer can be read
    log.querySelectorAll('.gp-hello, .gp-again').forEach(function (x) { x.remove(); });
    var mine = add('you', question), stop = waiting(), now = ++round, all = talk.concat({ role: 'user', content: question }).slice(-9);
    var control = new AbortController(), limit = setTimeout(function () { control.abort(); }, 65000);
    cancel = function () {
      round++; clearTimeout(limit); control.abort(); stop(); mine.remove(); finish();
      if (!talk.length && !log.children.length) start();
      if (!text.value) { text.value = question; paint(); }
      text.focus({ preventScroll: true });
    };
    fetch(box.dataset.address, { method: 'POST', signal: control.signal, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ messages: all }) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(r.status === 429 ? j.error : ''); return j.answer; }); })
      .then(function (answer) {
        if (now !== round) return;
        stop(); add('them', answer); talk = all.concat({ role: 'assistant', content: answer }); keep();
        log.scrollTop = mine.offsetTop - 16; // a long answer is read from its start
      })
      .catch(function (e) {
        if (now !== round) return;
        stop();
        var sorry = add('them', navigator.onLine === false ? 'You are not connected to the internet. Connect, then try again.' : /wait a few/.test(e.message) ? e.message : 'I can’t answer right now. Please try again, or write to us here: ' + SITE + '/contact');
        var again = document.createElement('button');
        again.type = 'button'; again.className = 'gp-again'; again.textContent = 'Try again';
        again.onclick = function () { if (busy) return; mine.remove(); sorry.remove(); again.remove(); ask(question); };
        log.append(again); newest();
      })
      .then(function () { clearTimeout(limit); if (now === round) finish(); });
  }

  text.oninput = paint;
  form.onsubmit = function (e) { e.preventDefault(); if (busy) cancel(); else ask(text.value); };
  text.onkeydown = function (e) { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); ask(text.value); } };
  function start() {
    log.innerHTML = first; fresh.hidden = true; down.hidden = true;
    log.querySelectorAll('.gp-starters button').forEach(function (b) { b.onclick = function () { ask(b.textContent); panel.focus({ preventScroll: true }); }; });
  }
  fresh.onclick = function () {
    if (busy) cancel();
    talk = []; text.value = ''; paint(); start(); keep(); panel.focus({ preventScroll: true });
  };
  start(); paint();

  var before = kept();
  if (Array.isArray(before.talk) && before.talk.length) {
    log.textContent = '';
    talk = before.talk.filter(function (m) { return m && typeof m.content === 'string'; });
    talk.forEach(function (m) { add(m.role === 'user' ? 'you' : 'them', m.content); });
    fresh.hidden = false;
    if (before.open && !small.matches && window.innerWidth > 900) show(true, true); // on a phone it would cover the page they chose
  }
})();
