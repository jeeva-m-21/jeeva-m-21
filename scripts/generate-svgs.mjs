import { mkdirSync, writeFileSync } from 'node:fs';

mkdirSync('assets', { recursive: true });

const FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif";

function esc(str) {
  return String(str)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

function pillsSvg(items, startX, y, { fill, border, text }) {
  let x = startX;
  return items
    .map((label) => {
      const w = Math.max(54, label.length * 7.6 + 22);
      const out = `<g transform="translate(${x}, ${y})">
        <rect width="${w.toFixed(0)}" height="24" rx="12" fill="${fill}" stroke="${border}" stroke-width="1" />
        <text x="${(w / 2).toFixed(1)}" y="16" fill="${text}" font-family="${FONT}" font-size="11.5" font-weight="500" text-anchor="middle">${esc(label)}</text>
      </g>`;
      x += w + 8;
      return out;
    })
    .join('\n');
}

function buildHeroSvg(mode) {
  const isDark = mode === 'dark';
  const title = isDark ? '#E6EDF3' : '#1F2328';
  const muted = isDark ? '#8B949E' : '#656D76';
  const border = isDark ? '#30363D' : '#D0D7DE';
  const pillFill = isDark ? 'rgba(110, 118, 129, 0.12)' : 'rgba(175, 184, 193, 0.16)';
  const accent = isDark ? '#58A6FF' : '#1F2DE6';

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 200" width="1200" height="200" fill="none">
  <rect x="0.5" y="0.5" width="1199" height="199" rx="10" stroke="${border}"/>

  <!-- Status indicator -->
  <g transform="translate(36, 30)">
    <circle cx="6" cy="10" r="4" fill="${accent}"/>
    <circle cx="6" cy="10" r="7.5" fill="${accent}" fill-opacity="0.22"/>
    <text x="20" y="14" fill="${accent}" font-family="${FONT}" font-size="12" font-weight="600" letter-spacing="0.04em">OPEN TO SDE &amp; AI INFRASTRUCTURE ROLES</text>
  </g>

  <text x="1164" y="44" fill="${muted}" font-family="${FONT}" font-size="13" font-weight="500" text-anchor="end">jeeva.website ↗</text>

  <text x="36" y="96" fill="${title}" font-family="${FONT}" font-size="40" font-weight="700" letter-spacing="-0.03em">Jeeva M</text>
  <text x="36" y="128" fill="${muted}" font-family="${FONT}" font-size="17" font-weight="400">Software Development Engineer · Backend Retrieval, Local-First MCP &amp; C++17 Systems</text>

  ${pillsSvg(['FastAPI + pgvector', 'Next.js 15 + TypeScript', 'PostGIS + MCP', 'Zero-Alloc C++17', 'Chennai, India'], 36, 150, {
    fill: pillFill,
    border,
    text: title,
  })}
</svg>`;
}

function buildExperienceSvg(mode) {
  const isDark = mode === 'dark';
  const title = isDark ? '#E6EDF3' : '#1F2328';
  const body = isDark ? '#C9D1D9' : '#424A53';
  const muted = isDark ? '#8B949E' : '#656D76';
  const border = isDark ? '#30363D' : '#D0D7DE';
  const rail = isDark ? '#30363D' : '#D0D7DE';
  const accent = isDark ? '#58A6FF' : '#1F2DE6';

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 210" width="1200" height="210" fill="none">
  <rect x="0.5" y="0.5" width="1199" height="209" rx="10" stroke="${border}"/>
  <line x1="36" y1="44" x2="1164" y2="44" stroke="${rail}" stroke-width="1.5"/>

  <!-- Zevaras -->
  <circle cx="36" cy="44" r="5" fill="${accent}"/>
  <text x="36" y="26" fill="${muted}" font-family="${FONT}" font-size="11.5" font-weight="600">MAY – JUL 2026</text>
  <text x="36" y="76" fill="${title}" font-family="${FONT}" font-size="17" font-weight="700">Zevaras</text>
  <text x="36" y="96" fill="${accent}" font-family="${FONT}" font-size="13" font-weight="600">SDE Intern · Chennai</text>
  <text x="36" y="122" fill="${body}" font-family="${FONT}" font-size="12.5">FastAPI RAG · Dense + BM25 + RRF</text>
  <text x="36" y="140" fill="${body}" font-family="${FONT}" font-size="12.5">BGE reranker · Bedrock adapter</text>
  <text x="36" y="158" fill="${muted}" font-family="${FONT}" font-size="12">ChromaDB → PostgreSQL pgvector</text>

  <!-- IISc -->
  <circle cx="330" cy="44" r="5" fill="${accent}"/>
  <text x="330" y="26" fill="${muted}" font-family="${FONT}" font-size="11.5" font-weight="600">MAY – JUN 2025</text>
  <text x="330" y="76" fill="${title}" font-family="${FONT}" font-size="17" font-weight="700">IISc Bangalore</text>
  <text x="330" y="96" fill="${accent}" font-family="${FONT}" font-size="13" font-weight="600">AI/ML Intern · M.S. Bobji Lab</text>
  <text x="330" y="122" fill="${body}" font-family="${FONT}" font-size="12.5">3.1M-param YOLOv8 Nano</text>
  <text x="330" y="140" fill="${body}" font-family="${FONT}" font-size="12.5">0.674 mAP@0.5 (4,812 polygons)</text>
  <text x="330" y="158" fill="${muted}" font-family="${FONT}" font-size="12">78 ms on Snapdragon 855</text>

  <!-- HCLTech -->
  <circle cx="624" cy="44" r="5" fill="${muted}"/>
  <text x="624" y="26" fill="${muted}" font-family="${FONT}" font-size="11.5" font-weight="600">2024</text>
  <text x="624" y="76" fill="${title}" font-family="${FONT}" font-size="17" font-weight="700">HCLTech</text>
  <text x="624" y="96" fill="${muted}" font-family="${FONT}" font-size="13" font-weight="600">SWE Intern · Chennai</text>
  <text x="624" y="122" fill="${body}" font-family="${FONT}" font-size="12.5">Enterprise software delivery</text>
  <text x="624" y="140" fill="${body}" font-family="${FONT}" font-size="12.5">Structured review &amp; CI/CD</text>
  <text x="624" y="158" fill="${muted}" font-family="${FONT}" font-size="12">1st Prize · Embedded Hackathon</text>

  <!-- VIT Chennai -->
  <circle cx="918" cy="44" r="5" fill="${title}"/>
  <text x="918" y="26" fill="${muted}" font-family="${FONT}" font-size="11.5" font-weight="600">2023 – 2028</text>
  <text x="918" y="76" fill="${title}" font-family="${FONT}" font-size="17" font-weight="700">VIT Chennai</text>
  <text x="918" y="96" fill="${muted}" font-family="${FONT}" font-size="12.5">Integrated M.Tech Software Eng.</text>
  <text x="918" y="128" fill="${accent}" font-family="${FONT}" font-size="19" font-weight="700">9.07 / 10.00 CGPA</text>
  <text x="918" y="152" fill="${body}" font-family="${FONT}" font-size="12">Merit Student Award (Twice)</text>
  <text x="918" y="170" fill="${muted}" font-family="${FONT}" font-size="12">ACM Frontend Kickstart Lead</text>
</svg>`;
}

writeFileSync('assets/hero-dark.svg', buildHeroSvg('dark'));
writeFileSync('assets/hero-light.svg', buildHeroSvg('light'));
writeFileSync('assets/experience-dark.svg', buildExperienceSvg('dark'));
writeFileSync('assets/experience-light.svg', buildExperienceSvg('light'));
console.log('Generated transparent adaptive SVGs.');
