// Checks that the Studio preview (studio.js) and the real pages (tools/content.py) are drawn the same.
// Run from the repository root:  node tools/test_studio.mjs
import { execFileSync } from 'node:child_process';
import { readFileSync, readdirSync } from 'node:fs';
import vm from 'node:vm';
const m = { exports: {} };
vm.runInNewContext(readFileSync('studio.js', 'utf8'), { module: m, TextDecoder, Error });
const { draw, walk, newText, newImg, checkItem, cleanVideo } = m.exports;
const odd = `Tom's "big" <b>day</b> & more`;
const P = 'assets/photos/dancers.webp';
const data = {
  news: [{ title: odd, kind: 'Event', date: '2027-02-04', text: `One\n\n Two  <script>x</script>\nstill two`, place: odd }, { title: 'B', kind: 'News', date: '2027-02-04', text: 'x', photo: P, photo_description: odd, video_link: 'https://www.youtube.com/watch?v=abcdefghijk' }, { title: 'C', kind: 'News', date: '2028-12-31', text: 'x' }],
  testimonials: [{ words: `${odd}\n\nagain`, name: odd, role: odd }, { words: 'x', name: 'y' }],
  team: JSON.parse(readFileSync('content/team.json', 'utf8')),
  media: [{ title: odd, type: 'Photo', file: P, description: odd }, { title: 'v', type: 'Video', video_link: 'https://www.youtube.com/watch?v=abcdefghijk' }, { title: 'p', type: 'Photo', file: P }]
};
const pages = readdirSync('.').filter(f => f.endsWith('.html') && !/^(google|studio|404|support-donate)/.test(f));
const edits = {}, mine = {};
for (const p of pages) {
  const src = readFileSync(p, 'utf8').replace(/\r\n/g, '\n');
  if (walk(src, (k, i, s) => s) !== src) throw Error('walk changes ' + p);
  edits[p] = [];
  mine[p] = walk(src, (k, i, s) => {
    if (k === 'image') { const e = { old: s.match(/ src="([^"]*)"/)[1], src: P, alt: odd, width: 7, height: 9 }; edits[p].push({ image: i, ...e }); return newImg(s, e); }
    if (/USD \d|\+231|@joshua|Boulevard|Bentolcity, Liberia/.test(s)) return s;
    const t = `N${i} ${odd}`; edits[p].push({ text: i, old: s, new: t }); return newText(s, t);
  });
}
const py = JSON.parse(execFileSync('python3', ['-c', `
import sys,json;sys.path.insert(0,'tools');import content as c
d=json.load(sys.stdin);real=c.load
c.load=lambda n:d['data'].get(n) if n in d['data'] else real(n)
o={n:getattr(c,n)() for n in d['data']}
c.load=lambda n:[]
e={n:getattr(c,n)() for n in d['data']}
print(json.dumps([o,e,{p:c.edit_page((c.ROOT/p).read_text(encoding='utf-8'),x) for p,x in d['edits'].items()}]))`], { input: JSON.stringify({ data, edits }), maxBuffer: 1e9 }));
let bad = 0;
const same = (n, a, b) => { if (a !== b) { bad++; let i = 0; while (a[i] === b[i]) i++; console.log('DIFFERENT', n, '\n js', a.slice(i - 40, i + 60), '\n py', b.slice(i - 40, i + 60)); } };
for (const n in data) { same(n, draw[n](data[n]), py[0][n]); same(n + ' empty', draw[n]([]), py[1][n]); }
for (const p of pages) same(p, mine[p], py[2][p]);
console.log(pages.length, 'pages and', Object.keys(data).length, 'lists compared,', Object.values(edits).flat().length, 'edits,', bad, 'different');
process.exit(bad ? 1 : 0);
