#!/usr/bin/env node
// Builds the three SVGs used by README.md from your GitHub activity.
//   node scripts/build-profile.mjs          -> live data (needs GH_TOKEN)
//   node scripts/build-profile.mjs --demo   -> fake data, for previewing the design
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const LOGIN = process.env.PROFILE_LOGIN || 'yared-ayele-debela';
const TOKEN = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
const DEMO = process.argv.includes('--demo');
const OUT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'assets');

// ---------- design tokens ----------
const C = {
  bg: '#2C001E',        // aubergine
  line: '#5E2750',      // plum
  text: '#F7F1EC',
  muted: '#BBA6B4',
  orange: '#E95420',
  peach: '#FFB27A',
  heat: ['#3B112D', '#74293A', '#B04427', '#E95420', '#FFB27A'],
  langs: ['#E95420', '#FFB27A', '#C0569F', '#6FB6A8', '#EBD08C', '#8C7A94'],
};
const FONT = "Ubuntu, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif";

// ---------- helpers ----------
const fmt = (n) => Math.round(n).toLocaleString('en-US');
const r1 = (n) => Math.round(n * 10) / 10;
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const DAY = 864e5;

function frame(w, h, title, desc, body) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-labelledby="t d" font-family="${esc(FONT)}">
<title id="t">${esc(title)}</title><desc id="d">${esc(desc)}</desc>
<rect x="0.5" y="0.5" width="${w - 1}" height="${h - 1}" rx="18" fill="${C.bg}" stroke="${C.line}"/>
${body}
</svg>
`;
}
const text = (x, y, s, { size = 14, weight = 400, fill = C.text, anchor = 'start', base } = {}) =>
  `<text x="${r1(x)}" y="${r1(y)}" font-size="${size}" font-weight="${weight}" fill="${fill}" text-anchor="${anchor}"${base ? ` dominant-baseline="${base}"` : ''}>${esc(s)}</text>`;

function sector(cx, cy, r0, r1_, a0, a1) {
  const p = (r, a) => `${r1(cx + r * Math.cos(a))} ${r1(cy + r * Math.sin(a))}`;
  return `M${p(r1_, a0)}A${r1_} ${r1_} 0 0 1 ${p(r1_, a1)}L${p(r0, a1)}A${r0} ${r0} 0 0 0 ${p(r0, a0)}Z`;
}

// ---------- data ----------
async function gql(query, variables) {
  const res = await fetch('https://api.github.com/graphql', {
    method: 'POST',
    headers: { Authorization: `bearer ${TOKEN}`, 'Content-Type': 'application/json', 'User-Agent': 'profile-readme-builder' },
    body: JSON.stringify({ query, variables }),
  });
  const json = await res.json();
  if (!res.ok || json.errors) throw new Error(`GitHub API error: ${JSON.stringify(json.errors || json.message)}`);
  return json.data;
}

async function liveData() {
  if (!TOKEN) throw new Error('Set GH_TOKEN (or GITHUB_TOKEN) to fetch live data, or run with --demo.');
  const to = new Date();
  const from = new Date(to.getTime() - 364 * DAY);
  const profile = await gql(
    `query($login:String!,$from:DateTime!,$to:DateTime!){
      user(login:$login){
        createdAt
        contributionsCollection(from:$from,to:$to){
          totalCommitContributions totalPullRequestContributions
          totalPullRequestReviewContributions totalRepositoryContributions
          restrictedContributionsCount
          contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } }
        }
      }
    }`,
    { login: LOGIN, from: from.toISOString(), to: to.toISOString() },
  );
  const u = profile.user;
  const days = u.contributionsCollection.contributionCalendar.weeks.flatMap((w) => w.contributionDays);

  const repos = [];
  let after = null;
  for (;;) {
    const page = await gql(
      `query($login:String!,$after:String){
        user(login:$login){
          repositories(first:100,after:$after,privacy:PUBLIC,isFork:false,ownerAffiliations:OWNER){
            nodes{ createdAt stargazerCount primaryLanguage{ name } }
            pageInfo{ hasNextPage endCursor }
          }
        }
      }`,
      { login: LOGIN, after },
    );
    const r = page.user.repositories;
    repos.push(...r.nodes.map((n) => ({ createdAt: n.createdAt, stars: n.stargazerCount, lang: n.primaryLanguage?.name || null })));
    if (!r.pageInfo.hasNextPage) break;
    after = r.pageInfo.endCursor;
  }
  const cc = u.contributionsCollection;
  return {
    days, repos, since: new Date(u.createdAt).getUTCFullYear(),
    types: [
      ['Commits', cc.totalCommitContributions],
      ['Pull requests', cc.totalPullRequestContributions],
      ['Code reviews', cc.totalPullRequestReviewContributions],
      ['New repos', cc.totalRepositoryContributions],
      ['Private work', cc.restrictedContributionsCount],
    ],
  };
}

function demoData() {
  let s = 7;
  const rnd = () => ((s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296);
  const today = new Date();
  const days = [];
  for (let i = 364; i >= 0; i--) {
    const d = new Date(today.getTime() - i * DAY);
    const wd = d.getUTCDay();
    const ramp = i < 75 ? 3.2 : i < 200 ? 1.2 : 0.5;
    let n = rnd() < (wd === 0 || wd === 6 ? 0.35 : 0.6) * Math.min(1, ramp) ? Math.round(rnd() * 14 * ramp) : 0;
    if (i === 60) n = 79;
    days.push({ date: d.toISOString().slice(0, 10), contributionCount: n });
  }
  const langs = ['PHP', 'JavaScript', 'TypeScript', 'Java', 'Python', 'Blade', 'Shell', null];
  const repos = Array.from({ length: 48 }, (_, i) => ({
    createdAt: new Date(today.getTime() - rnd() * 900 * DAY).toISOString(),
    stars: rnd() < 0.2 ? Math.ceil(rnd() * 5) : 0,
    lang: langs[Math.min(langs.length - 1, Math.floor(rnd() * rnd() * langs.length * 1.3))],
  }));
  return { days, repos, since: 2021, types: [['Commits', 640], ['Pull requests', 41], ['Code reviews', 6], ['New repos', 22], ['Private work', 1180]] };
}

// ---------- derived numbers ----------
function derive(d) {
  const days = [...d.days].sort((a, b) => a.date.localeCompare(b.date));
  const total = days.reduce((a, x) => a + x.contributionCount, 0);

  let longest = { len: 0, end: null }, run = 0;
  days.forEach((x) => {
    run = x.contributionCount > 0 ? run + 1 : 0;
    if (run > longest.len) longest = { len: run, end: x.date };
  });
  let current = 0, i = days.length - 1;
  if (days[i] && days[i].contributionCount === 0) i--; // today may not have happened yet
  while (i >= 0 && days[i].contributionCount > 0) { current++; i--; }

  const best = days.reduce((a, x) => (x.contributionCount > a.contributionCount ? x : a), days[0]);
  const active = days.filter((x) => x.contributionCount > 0).length;

  // last 12 calendar months, oldest first
  const now = new Date();
  const months = [];
  for (let k = 11; k >= 0; k--) {
    const m = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() - k, 1));
    months.push({ key: m.toISOString().slice(0, 7), label: MONTHS[m.getUTCMonth()], year: m.getUTCFullYear(), total: 0 });
  }
  days.forEach((x) => { const m = months.find((mm) => mm.key === x.date.slice(0, 7)); if (m) m.total += x.contributionCount; });

  const counts = {};
  d.repos.forEach((r) => { const k = r.lang || 'Other'; counts[k] = (counts[k] || 0) + 1; });
  const ranked = Object.entries(counts).filter(([k]) => k !== 'Other').sort((a, b) => b[1] - a[1]);
  const top = ranked.slice(0, 5);
  const other = (counts.Other || 0) + ranked.slice(5).reduce((a, [, n]) => a + n, 0);
  const langs = other ? [...top, ['Other', other]] : top;

  const year = now.getUTCFullYear();
  return {
    days, total, longest, current, best, active, months, langs,
    peak: months.reduce((a, b) => (b.total > a.total ? b : a), months[0]),
    repoCount: d.repos.length,
    repoThisYear: d.repos.filter((r) => new Date(r.createdAt).getUTCFullYear() === year).length,
    stars: d.repos.reduce((a, r) => a + r.stars, 0),
    years: Math.max(1, year - d.since),
    since: d.since,
    types: d.types,
    stamp: `${now.getUTCDate()} ${MONTHS[now.getUTCMonth()]} ${year}`,
  };
}

// ---------- hero ----------
function hero(x) {
  const W = 960, H = 330, cx = 746, cy = 166, r0 = 40, L = 92;
  const max = Math.max(...x.months.map((m) => m.total), 1);
  const step = (Math.PI * 2) / 12;
  let petals = '', labels = '';
  x.months.forEach((m, i) => {
    const mid = -Math.PI / 2 + (i + 0.5) * step;
    const len = 4 + L * Math.sqrt(m.total / max);
    const isPeak = m === x.peak && m.total > 0;
    petals += `<path d="${sector(cx, cy, r0, r0 + len, mid - step * 0.4, mid + step * 0.4)}" fill="${isPeak ? C.peach : C.orange}" opacity="${isPeak ? 1 : 0.8}"><title>${m.label} ${m.year}: ${fmt(m.total)}</title></path>`;
    const lr = r0 + L + 17;
    labels += text(cx + lr * Math.cos(mid), cy + lr * Math.sin(mid), m.label, { size: 11, fill: isPeak ? C.peach : C.muted, anchor: 'middle', base: 'central', weight: isPeak ? 700 : 400 });
  });

  const chips = ['Laravel + Spring Boot', 'AWS + Docker', 'RAG + Bedrock'];
  let cxp = 48, chipSvg = '';
  chips.forEach((c) => {
    const w = Math.round(c.length * 7.4 + 28);
    chipSvg += `<rect x="${cxp}" y="196" width="${w}" height="30" rx="15" fill="none" stroke="${C.line}"/>` + text(cxp + w / 2, 211, c, { size: 13, anchor: 'middle', base: 'central', fill: C.text });
    cxp += w + 10;
  });

  const body = `
${text(48, 98, 'Yared Debela', { size: 54, weight: 700 })}
${text(48, 140, 'Software engineer building backends,', { size: 20, fill: C.muted })}
${text(48, 166, 'cloud systems and AI-powered apps.', { size: 20, fill: C.muted })}
${chipSvg}
${text(48, 262, "Mestre, Italy. MSc Computer Science at Ca' Foscari, Venice.", { size: 14, fill: C.muted })}
${text(48, 286, `Busiest month this year: ${x.peak.label}, with ${fmt(x.peak.total)} contributions.`, { size: 14, fill: C.muted })}
<circle cx="${cx}" cy="${cy}" r="${r0 - 4}" fill="none" stroke="${C.line}"/>
${petals}
${labels}
${text(cx, cy - 4, fmt(x.total), { size: 20, weight: 700, anchor: 'middle', base: 'central' })}
${text(cx, cy + 15, 'past year', { size: 10, fill: C.muted, anchor: 'middle', base: 'central' })}`;
  return frame(W, H, 'Yared Debela, software engineer', `A ring of twelve petals, one per month, sized by contributions. ${fmt(x.total)} contributions in the past year.`, body);
}

// ---------- activity ----------
function activity(x) {
  const W = 960, left = 40 + 28, top = 196;
  const first = new Date(x.days[0].date + 'T00:00:00Z');
  const cols = [];
  x.days.forEach((d) => {
    const dt = new Date(d.date + 'T00:00:00Z');
    const wd = dt.getUTCDay();
    const week = Math.floor((dt - first + first.getUTCDay() * DAY) / (7 * DAY));
    (cols[week] ||= []).push({ ...d, wd, month: dt.getUTCMonth() });
  });
  const step = Math.min(16, (W - 80 - 28) / cols.length), cell = step - 3;

  const nz = x.days.map((d) => d.contributionCount).filter((n) => n > 0).sort((a, b) => a - b);
  const q = (p) => nz[Math.min(nz.length - 1, Math.floor(nz.length * p))] || 1;
  const t1 = q(0.25), t2 = q(0.5), t3 = q(0.75);
  const level = (n) => (n === 0 ? 0 : n <= t1 ? 1 : n <= t2 ? 2 : n <= t3 ? 3 : 4);

  let cells = '', months = '', lastLabelX = -99, lastMonth = -1;
  cols.forEach((col, w) => {
    const px = left + w * step;
    col.forEach((d) => {
      cells += `<rect x="${r1(px)}" y="${top + d.wd * step}" width="${cell}" height="${cell}" rx="3" fill="${C.heat[level(d.contributionCount)]}"><title>${d.date}: ${d.contributionCount}</title></rect>`;
    });
    const m = col[0].month;
    if (m !== lastMonth && px - lastLabelX > 38) { months += text(px, top - 10, MONTHS[m], { size: 11, fill: C.muted }); lastLabelX = px; }
    lastMonth = m;
  });
  const wdLabels = [[1, 'Mon'], [3, 'Wed'], [5, 'Fri']].map(([i, s]) => text(40, top + i * step + cell - 2, s, { size: 11, fill: C.muted })).join('');

  const dayWord = (n) => `${n} ${n === 1 ? 'day' : 'days'}`;
  const nice = (iso) => { const d = new Date(iso + 'T00:00:00Z'); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`; };
  const stats = [
    [dayWord(x.current), 'current streak'],
    [dayWord(x.longest.len), `longest streak, ending ${x.longest.end ? nice(x.longest.end) : 'n/a'}`],
    [fmt(x.best.contributionCount), `best day, ${nice(x.best.date)}`],
    [`${x.active} of ${x.days.length}`, 'days with activity'],
  ].map(([v, l], i) => text(40 + i * 225, 120, v, { size: 30, weight: 700, fill: i === 0 ? C.orange : C.text }) + text(40 + i * 225, 144, l, { size: 12, fill: C.muted })).join('');

  const legendX = W - 40 - 5 * 16 - 70;
  const legend = text(legendX, top + 7 * step + 22, 'Less', { size: 11, fill: C.muted }) +
    C.heat.map((c, i) => `<rect x="${legendX + 32 + i * 16}" y="${top + 7 * step + 12}" width="12" height="12" rx="3" fill="${c}"/>`).join('') +
    text(legendX + 32 + 5 * 16 + 4, top + 7 * step + 22, 'More', { size: 11, fill: C.muted });

  const H = top + 7 * step + 46;
  const body = `
${text(40, 52, `${fmt(x.total)} contributions in the last year`, { size: 22, weight: 700 })}
${text(40, 74, `Refreshed ${x.stamp}`, { size: 12, fill: C.muted })}
${stats}
<line x1="40" y1="164" x2="${W - 40}" y2="164" stroke="${C.line}"/>
${months}${wdLabels}${cells}${legend}`;
  return frame(W, Math.round(H), 'Contribution calendar', `Contribution heatmap for the last year: ${fmt(x.total)} contributions, current streak ${x.current} days.`, body);
}

// ---------- mix ----------
function mix(x) {
  const W = 960, H = 338;
  const nums = [[fmt(x.repoCount), 'public repos'], [fmt(x.repoThisYear), 'started this year'], [fmt(x.stars), 'stars'], [fmt(x.years), `years on GitHub, since ${x.since}`]]
    .map(([v, l], i) => text(40 + i * 225, 66, v, { size: 34, weight: 700, fill: i === 1 ? C.orange : C.text }) + text(40 + i * 225, 90, l, { size: 12, fill: C.muted })).join('');

  // languages: one stacked bar + legend
  const total = x.langs.reduce((a, [, n]) => a + n, 0) || 1;
  const barX = 40, barW = 400, barY = 176;
  let cx = barX, segs = '', legend = '';
  x.langs.forEach(([name, n], i) => {
    const w = (n / total) * barW, col = name === 'Other' ? C.langs[5] : C.langs[i % 5];
    segs += `<rect x="${r1(cx)}" y="${barY}" width="${r1(Math.max(w - 2, 1))}" height="18" rx="4" fill="${col}"><title>${esc(name)}: ${n}</title></rect>`;
    cx += w;
    const lx = barX + (i % 2) * 210, ly = barY + 46 + Math.floor(i / 2) * 26;
    legend += `<circle cx="${lx + 5}" cy="${ly - 4}" r="5" fill="${col}"/>` + text(lx + 18, ly, name, { size: 13 }) + text(lx + 190, ly, String(n), { size: 13, weight: 700, anchor: 'end' });
  });

  // contribution types: horizontal bars
  const tmax = Math.max(...x.types.map(([, n]) => n), 1);
  const bars = x.types.map(([name, n], i) => {
    const y = 168 + i * 34, w = Math.max(3, (n / tmax) * 250);
    return text(520, y + 13, name, { size: 13, fill: C.muted }) +
      `<rect x="640" y="${y}" width="${r1(w)}" height="18" rx="4" fill="${name === 'Private work' ? C.line : C.orange}"/>` +
      text(640 + w + 10, y + 13, fmt(n), { size: 13, weight: 700 });
  }).join('');

  const body = `
${nums}
<line x1="40" y1="116" x2="${W - 40}" y2="116" stroke="${C.line}"/>
${text(40, 148, 'Languages, by repo', { size: 18, weight: 700 })}
${text(520, 148, 'Kinds of work this year', { size: 18, weight: 700 })}
${segs}${legend}${bars}`;
  return frame(W, H, 'Repositories and contribution mix', `${x.repoCount} public repositories, grouped by main language, and the contribution types of the past year.`, body);
}

// ---------- run ----------
const data = DEMO ? demoData() : await liveData();
const x = derive(data);
await mkdir(OUT, { recursive: true });
await writeFile(path.join(OUT, 'hero.svg'), hero(x));
await writeFile(path.join(OUT, 'activity.svg'), activity(x));
await writeFile(path.join(OUT, 'mix.svg'), mix(x));
console.log(`${DEMO ? 'Demo' : 'Live'} charts written to ${OUT}`);
