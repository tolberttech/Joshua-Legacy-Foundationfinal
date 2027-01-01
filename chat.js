/* The "Ask Joshua Legacy Foundation" box. The key is not here: questions go to our own small server, which holds it. */
(function () {
  'use strict';
  var box = document.getElementById('grandpa');
  if (!box) return;
  var $ = function (q) { return box.querySelector(q); };
  var open = $('.gp-open'), panel = $('.gp-panel'), log = $('.gp-log'), form = $('form'), text = $('textarea'), send = form.querySelector('button');
  var first = log.innerHTML, talk = [], busy = false, round = 0;
  var CONTACT = 'https://joshualegacyfoundation.org/contact.html';
  box.hidden = false;
  panel.tabIndex = -1;

  /* The chat stays in this browser tab, so that it is still there on the next page. */
  function keep() { try { sessionStorage.setItem('ask-chat', JSON.stringify({ talk: talk, open: !panel.hidden })); } catch (e) { /* private mode */ } }
  function kept() { try { return JSON.parse(sessionStorage.getItem('ask-chat')) || {}; } catch (e) { return {}; } }

  var fresh = document.createElement('button');
  fresh.type = 'button'; fresh.className = 'gp-new'; fresh.textContent = 'New chat'; fresh.hidden = true;
  $('.gp-close').before(fresh);
  fresh.onclick = function () {
    round++; talk = []; busy = send.disabled = false; fresh.hidden = true;
    log.innerHTML = first; starters(); keep(); text.focus();
  };

  function show(on, quiet) {
    panel.hidden = !on; open.hidden = on;
    open.setAttribute('aria-expanded', String(on));
    /* On a phone the keyboard would hide the chat, so it waits for a tap on the box. */
    if (!quiet) (on ? (window.matchMedia('(hover: hover)').matches ? text : panel) : open).focus();
    keep();
  }
  open.onclick = function () { show(true); };
  $('.gp-close').onclick = function () { show(false); };
  panel.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.stopPropagation(); show(false); } });

  /* Answers are shown as plain text. Only addresses on this website become links. */
  function add(who, words) {
    var p = document.createElement('p');
    p.className = who;
    words.replace(/\*\*|^#+ /gm, '').split(/(https:\/\/(?:www\.)?joshualegacyfoundation\.org(?:\/(?:[\w-]+\.html)?)?)/).forEach(function (part, i) {
      if (i % 2) { var a = document.createElement('a'); a.href = part; a.textContent = part.replace(/^https:\/\/(www\.)?/, ''); p.appendChild(a); }
      else p.appendChild(document.createTextNode(part));
    });
    log.appendChild(p);
    log.scrollTop = who === 'them' ? p.offsetTop - 12 : log.scrollHeight;
    return p;
  }

  /* Moving dots, and words that change, so that a slow answer does not look stuck. */
  function waiting() {
    var p = add('them gp-wait', ''), dots = document.createElement('span'), words = document.createElement('span');
    dots.className = 'gp-dots'; dots.setAttribute('aria-hidden', 'true');
    for (var i = 0; i < 3; i++) dots.appendChild(document.createElement('i'));
    words.textContent = 'Thinking…';
    p.append(dots, words);
    log.scrollTop = log.scrollHeight;
    var timers = [[5000, 'Writing your answer…'], [13000, 'Almost there…'], [25000, 'Still working. Thank you for waiting.']].map(function (x) { return setTimeout(function () { words.textContent = x[1]; }, x[0]); });
    return function () { timers.forEach(clearTimeout); p.remove(); };
  }

  function ask(words) {
    words = words.trim().slice(0, 800);
    if (!words || busy) return;
    busy = send.disabled = true;
    text.value = ''; grow(); fresh.hidden = false;
    log.querySelectorAll('.gp-starters, .gp-again').forEach(function (x) { x.remove(); });
    var mine = add('you', words), stop = waiting(), now = ++round, all = talk.concat({ role: 'user', content: words }).slice(-9);
    var control = new AbortController(), limit = setTimeout(function () { control.abort(); }, 65000);
    fetch(box.dataset.address, { method: 'POST', signal: control.signal, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ messages: all }) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(r.status === 429 ? j.error : ''); return j.answer; }); })
      .then(function (answer) {
        if (now !== round) return;
        stop(); add('them', answer); talk = all.concat({ role: 'assistant', content: answer }); keep();
      })
      .catch(function (e) {
        if (now !== round) return;
        stop();
        var sorry = add('them', navigator.onLine === false ? 'You are not connected to the internet. Connect, then try again.' : /wait a few/.test(e.message) ? e.message : 'I can’t answer right now. Please try again, or write to us at ' + CONTACT);
        var again = document.createElement('button');
        again.type = 'button'; again.className = 'gp-again'; again.textContent = 'Try again';
        again.onclick = function () { if (busy) return; mine.remove(); sorry.remove(); again.remove(); ask(words); };
        log.appendChild(again); log.scrollTop = log.scrollHeight;
      })
      .then(function () { clearTimeout(limit); stop(); if (now === round) busy = send.disabled = false; });
  }

  function grow() { text.style.height = ''; text.style.height = Math.min(130, Math.max(48, text.scrollHeight + 2)) + 'px'; }
  text.oninput = grow;
  form.onsubmit = function (e) { e.preventDefault(); ask(text.value); };
  text.onkeydown = function (e) { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); ask(text.value); } };
  function starters() { log.querySelectorAll('.gp-starters button').forEach(function (b) { b.onclick = function () { ask(b.textContent); panel.focus(); }; }); }
  starters();

  var before = kept();
  if (Array.isArray(before.talk) && before.talk.length) {
    $('.gp-starters').remove();
    talk = before.talk.filter(function (m) { return m && typeof m.content === 'string'; });
    talk.forEach(function (m) { add(m.role === 'user' ? 'you' : 'them', m.content); });
    fresh.hidden = false;
    if (before.open && window.innerWidth > 900) show(true, true); // on a phone it would cover the page they chose
  }
})();
