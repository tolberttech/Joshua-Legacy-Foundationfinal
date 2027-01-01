/* Grandpa AI for the Studio, the page where staff change the website. Runs on Vercel, with the same GRANDPA_API_KEY as chat.js.
   Someone who signs in to the Studio can use it on any device. The key itself never leaves this server.
   1. The Studio sends its GitHub code once. The server asks GitHub if that code may change the website, and keeps no copy.
   2. The Studio gets a pass that works for 12 hours, and sends that with each message. */
import { createHmac, timingSafeEqual } from 'node:crypto';

const ALLOWED = ['https://joshualegacyfoundation.org', 'https://www.joshualegacyfoundation.org'];
const REPOSITORY = 'https://api.github.com/repos/tolberttech/Joshua-Legacy-Foundationfinal';
const GRANDPA = 'https://libgrandpaai.com/v1';
const HOURS = 12;

const key = () => (process.env.GRANDPA_API_KEY || '').replace(/[\s"']/g, ''); // a pasted space or quote mark is ignored
const sign = until => createHmac('sha256', key()).update('studio pass ' + until).digest('hex');
function passWorks(pass) {
  const [until, mark] = pass.split('.');
  if (!/^\d{13}$/.test(until) || !/^[0-9a-f]{64}$/.test(mark || '') || Number(until) < Date.now()) return false;
  return timingSafeEqual(Buffer.from(mark), Buffer.from(sign(until)));
}

async function mayChangeWebsite(code) {
  if (!/^[\w-]{20,255}$/.test(code)) return false;
  const r = await fetch(REPOSITORY, { signal: AbortSignal.timeout(10000), headers: { Authorization: 'Bearer ' + code, Accept: 'application/vnd.github+json', 'User-Agent': 'website-studio' } });
  if (r.status >= 500) throw Error('GitHub is down');
  return r.ok && ((await r.json()).permissions || {}).push === true;
}

async function handle(request) {
  const origin = request.headers.get('Origin') || '';
  const headers = { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', Vary: 'Origin' };
  const say = (status, body) => new Response(JSON.stringify(body), { status, headers });
  const no = (status, code, message) => say(status, { error: { code, message } });
  if (!ALLOWED.includes(origin)) return no(403, 'wrong_site', 'This address only works from the Studio.');
  headers['Access-Control-Allow-Origin'] = origin;
  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 204, headers: { ...headers, 'Access-Control-Allow-Methods': 'POST', 'Access-Control-Allow-Headers': 'Content-Type, Authorization', 'Access-Control-Max-Age': '86400' } });
  }
  if (request.method !== 'POST') return no(405, 'post_only', 'Only messages are accepted.');
  if (!key()) return no(503, 'no_key', 'The key is not set up on the server yet.');
  const [kind, secret = ''] = (request.headers.get('Authorization') || '').split(' ');
  const ask = (path, options) => fetch(GRANDPA + path, { ...options, headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key() } });

  try {
    if (kind === 'Bearer') { // opening: check the GitHub code, then give a pass
      if (!await mayChangeWebsite(secret)) return no(401, 'not_staff', 'This GitHub code cannot change the website.');
      const r = await ask('/key', { signal: AbortSignal.timeout(15000) }), about = await r.json().catch(() => ({}));
      if (!r.ok) return no(502, (about.error || {}).code || 'key_refused', 'Grandpa AI did not accept the key on the server.');
      const until = String(Date.now() + HOURS * 3600000);
      return say(200, { pass: until + '.' + sign(until), paused: !!about.paused, credit: about.credit_remaining_usd ?? null });
    }
    if (kind !== 'Studio' || !passWorks(secret)) return no(401, 'pass_ended', 'Open the Studio again.');
    let messages;
    try { messages = (await request.json()).messages; } catch { /* handled below */ }
    if (!Array.isArray(messages) || !messages.length || messages.length > 80) return no(400, 'unreadable', 'That message could not be read.');
    const r = await ask('/chat/completions', { method: 'POST', signal: AbortSignal.timeout(280000),
      body: JSON.stringify({ model: 'grandpa-ai', max_tokens: 6000, temperature: 0.2, grandpa: { mode: 'code', language: 'english' }, messages }) });
    const answer = await r.json().catch(() => ({}));
    if (r.ok) return say(200, { answer: String(answer.choices?.[0]?.message?.content || '') });
    const why = answer.error || {};
    console.error('Grandpa AI answered', r.status, why.code);
    return no(r.status === 401 ? 502 : r.status, String(why.code || ''), String(why.message || '').slice(0, 300));
  } catch { return no(502, 'unreachable', 'Grandpa AI is not available right now.'); }
}

export const POST = handle, OPTIONS = handle, GET = handle;
