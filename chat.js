/* The "Ask Joshua Legacy Foundation" box. The key is not here: questions go to our own small server, which holds it. */
(function () {
  'use strict';
  var box = document.getElementById('grandpa');
  if (!box) return;
  var $ = function (q) { return box.querySelector(q); };
  var open = $('.gp-open'), panel = $('.gp-panel'), log = $('.gp-log'), form = $('form'), text = $('textarea'), send = form.querySelector('button'), talk = [], busy = false;
  box.hidden = false;
  function show(on) {
    panel.hidden = !on; open.hidden = on;
    open.setAttribute('aria-expanded', String(on));
    (on ? text : open).focus();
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
  function ask(words) {
    words = words.trim().slice(0, 800);
    if (!words || busy) return;
    busy = send.disabled = true;
    text.value = '';
    var starters = $('.gp-starters');
    if (starters) starters.remove();
    add('you', words);
    var wait = add('them', 'Thinking…'), all = talk.concat({ role: 'user', content: words }).slice(-9);
    fetch(box.dataset.address, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ messages: all }) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(r.status === 429 ? j.error : ''); return j.answer; }); })
      .then(function (answer) { wait.remove(); add('them', answer); talk = all.concat({ role: 'assistant', content: answer }); })
      .catch(function (e) {
        wait.remove();
        add('them', /wait a few/.test(e.message) ? e.message : 'I can’t answer right now. Please try again later, or write to us at https://joshualegacyfoundation.org/contact.html');
        if (!text.value) text.value = words;
      })
      .then(function () { busy = send.disabled = false; });
  }
  form.onsubmit = function (e) { e.preventDefault(); ask(text.value); };
  text.onkeydown = function (e) { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); ask(text.value); } };
  box.querySelectorAll('.gp-starters button').forEach(function (b) { b.onclick = function () { ask(b.textContent); text.focus(); }; });
})();
