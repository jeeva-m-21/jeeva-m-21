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

function pillsSvg(items, startX, y, bg = '#14161A', border = '#262A33', textColor = '#EEF0F3') {
  let x = startX;
  return items
    .map((label) => {
      const w = Math.max(54, label.length * 7.6 + 22);
      const out = `<g transform="translate(${x}, ${y})">
        <rect width="${w.toFixed(0)}" height="24" rx="4" fill="${bg}" stroke="${border}" stroke-width="1" />
        <text x="${(w / 2).toFixed(1)}" y="16" fill="${textColor}" font-family="${FONT}" font-size="11.5" font-weight="500" text-anchor="middle">${esc(label)}</text>
      </g>`;
      x += w + 8;
      return out;
    })
    .join('\n');
}

// 1. Hero SVG (1200 x 250)
const heroSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 250" width="1200" height="250" fill="none">
  <defs>
    <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
      <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#181B22" stroke-width="1"/>
    </pattern>
    <linearGradient id="accentGlow" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#1F2DE6" stop-opacity="0.22"/>
      <stop offset="60%" stop-color="#1F2DE6" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="250" rx="12" fill="#0B0C0E"/>
  <rect width="1200" height="250" rx="12" fill="url(#grid)"/>
  <rect width="1200" height="250" rx="12" fill="url(#accentGlow)"/>
  <rect x="0.5" y="0.5" width="1199" height="249" rx="11.5" stroke="#222630"/>

  <!-- Status pill -->
  <g transform="translate(48, 38)">
    <rect width="232" height="26" rx="13" fill="#14161A" stroke="#262A33"/>
    <circle cx="16" cy="13" r="4" fill="#1F2DE6"/>
    <circle cx="16" cy="13" r="7" fill="#1F2DE6" fill-opacity="0.28"/>
    <text x="29" y="17" fill="#EEF0F3" font-family="${FONT}" font-size="11.5" font-weight="600" letter-spacing="0.04em">OPEN TO SDE &amp; AI INFRA</text>
  </g>

  <!-- Right-side domain badge -->
  <g transform="translate(972, 38)">
    <rect width="180" height="26" rx="4" fill="#1F2DE6"/>
    <text x="90" y="17" fill="#FFFFFF" font-family="${FONT}" font-size="12" font-weight="600" text-anchor="middle">jeeva.website ↗</text>
  </g>

  <!-- Main Title -->
  <text x="48" y="114" fill="#EEF0F3" font-family="${FONT}" font-size="44" font-weight="700" letter-spacing="-0.03em">Jeeva M</text>
  <text x="48" y="146" fill="#9AA2B0" font-family="${FONT}" font-size="18" font-weight="400">Software Development Engineer · Backend Retrieval, Local-First MCP &amp; C++17 Systems</text>

  <!-- Bottom Focus Pills -->
  ${pillsSvg(['FastAPI + pgvector', 'Next.js 15 + TypeScript', 'PostGIS + MCP', 'Zero-Alloc C++17', 'Chennai, India'], 48, 184)}
</svg>`;

writeFileSync('assets/hero.svg', heroSvg);

// 2. Project Card Generator (580 x 205)
function projectCardSvg({ title, subtitle, line1, line2, metric, stack, isLive = false }) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 205" width="580" height="205" fill="none">
  <rect width="580" height="205" rx="10" fill="#0B0C0E"/>
  <rect x="0.5" y="0.5" width="579" height="204" rx="9.5" stroke="${isLive ? '#1F2DE6' : '#222630'}" stroke-opacity="${isLive ? '0.65' : '1'}"/>
  <rect x="0" y="0" width="580" height="3" rx="1.5" fill="${isLive ? '#1F2DE6' : '#262A33'}"/>

  <text x="26" y="42" fill="#EEF0F3" font-family="${FONT}" font-size="22" font-weight="700" letter-spacing="-0.02em">${esc(title)}</text>
  ${
    isLive
      ? `<g transform="translate(476, 22)">
          <rect width="78" height="24" rx="4" fill="#1F2DE6"/>
          <circle cx="14" cy="12" r="3.5" fill="#FFFFFF"/>
          <text x="24" y="16" fill="#FFFFFF" font-family="${FONT}" font-size="11" font-weight="700">LIVE</text>
        </g>`
      : `<text x="554" y="40" fill="#5D6470" font-family="${FONT}" font-size="12" font-weight="500" text-anchor="end">2026 ↗</text>`
  }

  <text x="26" y="64" fill="#1F2DE6" font-family="${FONT}" font-size="13" font-weight="600">${esc(subtitle)}</text>

  <text x="26" y="96" fill="#C7CDD6" font-family="${FONT}" font-size="13.5">${esc(line1)}</text>
  <text x="26" y="116" fill="#C7CDD6" font-family="${FONT}" font-size="13.5">${esc(line2)}</text>

  <text x="26" y="144" fill="#9AA2B0" font-family="${FONT}" font-size="12" font-weight="500">${esc(metric)}</text>

  ${pillsSvg(stack, 26, 162)}
</svg>`;
}

writeFileSync(
  'assets/card-lekt.svg',
  projectCardSvg({
    title: 'Lekt',
    subtitle: 'Editorial arXiv Paper Reader · lekt.jeeva.website',
    line1: 'Daily arXiv preprint reader turning dense papers into scannable',
    line2: 'Problem, Method, Results, and Limitations cards.',
    metric: 'Daily arXiv ingest · Progressive disclosure UI',
    stack: ['TypeScript', 'Next.js', 'React', 'Tailwind CSS'],
    isLive: true,
  })
);

writeFileSync(
  'assets/card-shopfront.svg',
  projectCardSvg({
    title: 'Shopfront',
    subtitle: 'PostGIS + MCP Directory · shopfront-rouge.vercel.app',
    line1: 'Chennai local business directory with natural-language spatial',
    line2: 'search, reranking, and an official MCP Registry server.',
    metric: '234/234 Vitest · Playwright E2E · MCP Registry',
    stack: ['Next.js 15', 'PostGIS', 'MCP', 'Vitest'],
    isLive: true,
  })
);

writeFileSync(
  'assets/card-orient.svg',
  projectCardSvg({
    title: 'Orient',
    subtitle: 'Local-First MCP Codebase Map',
    line1: 'Deterministic Tree-sitter symbol map so developers and AI',
    line2: 'coding agents understand architecture without blind searching.',
    metric: '201 unit + 14 E2E tests · Zero telemetry',
    stack: ['TypeScript', 'MCP', 'Tree-sitter', 'Next.js'],
  })
);

writeFileSync(
  'assets/card-researchos.svg',
  projectCardSvg({
    title: 'ResearchOS',
    subtitle: 'DDD ML Engineering Platform',
    line1: 'Experiment tracking, block notebooks, hybrid vector + BM25 +',
    line2: 'trigram RRF search, and offline-first SDK.',
    metric: 'PostgreSQL + pgvector · Redis Streams · Terraform',
    stack: ['Python', 'FastAPI', 'PostgreSQL', 'Redis'],
  })
);

writeFileSync(
  'assets/card-eskf.svg',
  projectCardSvg({
    title: 'Path Finder ESKF',
    subtitle: 'Zero-Allocation C++17 Inertial Navigation',
    line1: '15-state Error-State Kalman Filter for IMU-only dead-reckoning',
    line2: 'with zero dynamic heap allocation in the hot loop.',
    metric: '2.102 m ATE RMSE · 12.80 ms/s · 23.52 MB peak RSS',
    stack: ['C++17', 'Python', '15-State ESKF'],
  })
);

writeFileSync(
  'assets/card-heatscape.svg',
  projectCardSvg({
    title: 'HeatScape GCC',
    subtitle: 'Geospatial ML Urban Heat Planner',
    line1: 'Urban heat risk map and intervention planner across all 15 zones',
    line2: 'and 200 wards of Greater Chennai Corporation.',
    metric: '15 Zones · 200 Wards · Docker Compose ready',
    stack: ['Next.js', 'FastAPI', 'PostGIS', 'XGBoost'],
  })
);

// 3. Experience & Education Timeline SVG (1200 x 235)
const expSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 235" width="1200" height="235" fill="none">
  <rect width="1200" height="235" rx="12" fill="#0B0C0E"/>
  <rect x="0.5" y="0.5" width="1199" height="234" rx="11.5" stroke="#222630"/>

  <!-- Timeline rail -->
  <line x1="48" y1="42" x2="1152" y2="42" stroke="#262A33" stroke-width="2"/>

  <!-- Node 1: Zevaras -->
  <circle cx="48" cy="42" r="6" fill="#1F2DE6"/>
  <text x="48" y="24" fill="#9AA2B0" font-family="${FONT}" font-size="11.5" font-weight="600">MAY – JUL 2026</text>
  <text x="48" y="76" fill="#EEF0F3" font-family="${FONT}" font-size="18" font-weight="700">Zevaras</text>
  <text x="48" y="98" fill="#1F2DE6" font-family="${FONT}" font-size="13" font-weight="600">SDE Intern · Chennai</text>
  <text x="48" y="124" fill="#C7CDD6" font-family="${FONT}" font-size="12.5">FastAPI RAG · Dense + BM25 + RRF</text>
  <text x="48" y="142" fill="#C7CDD6" font-family="${FONT}" font-size="12.5">BGE reranker · Bedrock adapter</text>
  <text x="48" y="160" fill="#9AA2B0" font-family="${FONT}" font-size="12">ChromaDB → PostgreSQL pgvector</text>

  <!-- Node 2: IISc -->
  <circle cx="340" cy="42" r="6" fill="#1F2DE6"/>
  <text x="340" y="24" fill="#9AA2B0" font-family="${FONT}" font-size="11.5" font-weight="600">MAY – JUN 2025</text>
  <text x="340" y="76" fill="#EEF0F3" font-family="${FONT}" font-size="18" font-weight="700">IISc Bangalore</text>
  <text x="340" y="98" fill="#1F2DE6" font-family="${FONT}" font-size="13" font-weight="600">AI/ML Intern · M.S. Bobji Lab</text>
  <text x="340" y="124" fill="#C7CDD6" font-family="${FONT}" font-size="12.5">3.1M-param YOLOv8 Nano</text>
  <text x="340" y="142" fill="#C7CDD6" font-family="${FONT}" font-size="12.5">0.674 mAP@0.5 (4,812 polygons)</text>
  <text x="340" y="160" fill="#9AA2B0" font-family="${FONT}" font-size="12">78 ms on Snapdragon 855</text>

  <!-- Node 3: HCLTech -->
  <circle cx="632" cy="42" r="6" fill="#5D6470"/>
  <text x="632" y="24" fill="#9AA2B0" font-family="${FONT}" font-size="11.5" font-weight="600">2024</text>
  <text x="632" y="76" fill="#EEF0F3" font-family="${FONT}" font-size="18" font-weight="700">HCLTech</text>
  <text x="632" y="98" fill="#9AA2B0" font-family="${FONT}" font-size="13" font-weight="600">SWE Intern · Chennai</text>
  <text x="632" y="124" fill="#C7CDD6" font-family="${FONT}" font-size="12.5">Enterprise software delivery</text>
  <text x="632" y="142" fill="#C7CDD6" font-family="${FONT}" font-size="12.5">Structured review &amp; CI/CD</text>
  <text x="632" y="160" fill="#9AA2B0" font-family="${FONT}" font-size="12">1st Prize · Embedded Hackathon</text>

  <!-- Node 4: VIT Chennai -->
  <rect x="900" y="60" width="268" height="145" rx="8" fill="#14161A" stroke="#262A33"/>
  <circle cx="920" cy="42" r="6" fill="#EEF0F3"/>
  <text x="920" y="24" fill="#9AA2B0" font-family="${FONT}" font-size="11.5" font-weight="600">2023 – 2028</text>
  <text x="918" y="88" fill="#EEF0F3" font-family="${FONT}" font-size="17" font-weight="700">VIT Chennai</text>
  <text x="918" y="110" fill="#9AA2B0" font-family="${FONT}" font-size="12.5">Integrated M.Tech Software Eng.</text>
  <text x="918" y="140" fill="#1F2DE6" font-family="${FONT}" font-size="20" font-weight="700">9.07 / 10.00 CGPA</text>
  <text x="918" y="166" fill="#C7CDD6" font-family="${FONT}" font-size="12">Merit Student Award (Twice)</text>
  <text x="918" y="184" fill="#9AA2B0" font-family="${FONT}" font-size="12">ACM Frontend Kickstart Lead</text>
</svg>`;

writeFileSync('assets/experience.svg', expSvg);
console.log('Generated 8 SVGs in assets/');
