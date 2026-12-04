/**
 * Cloudflare Worker: Real-time PC Vital Signs EKG for GitHub Profile README.
 *
 * Bindings required (see wrangler.toml):
 *   - KV Namespace: VITAL_KV
 *   - Secret: BEAT_TOKEN (set via `npx wrangler secret put BEAT_TOKEN`)
 */

const STALE_AFTER_MS = 15 * 60 * 1000; // 15 minutes without heartbeat -> asleep
const MONO_FONT = "'Cascadia Mono', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace";

function esc(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

function clampInt(val, min, max, fallback) {
  const n = Number(val);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(min, Math.min(max, Math.round(n)));
}

function buildEkgPath(status, bpmEquiv) {
  const y0 = 58.0;
  const xStart = 56.0;
  const xEnd = 864.0;

  if (status === "asleep") {
    return {
      d: `M ${xStart} ${y0} L 430 ${y0} L 444 ${y0 - 4} L 456 ${y0 + 3} L 468 ${y0} L ${xEnd} ${y0}`,
      peaks: [],
    };
  }

  const beats = status === "idle" ? 4 : Math.max(5, Math.min(8, Math.round(bpmEquiv / 16.0)));
  const amp = status === "idle" ? 0.65 : 1.0;
  const period = (xEnd - xStart) / beats;
  const pts = [`M ${xStart.toFixed(1)} ${y0.toFixed(1)}`];
  const peaks = [];

  for (let b = 0; b < beats; b++) {
    const mid = xStart + b * period + period * 0.45;
    pts.push(`L ${(mid - 26).toFixed(1)} ${y0.toFixed(1)}`);
    pts.push(`L ${(mid - 21).toFixed(1)} ${(y0 - 5.5 * amp).toFixed(1)}`);
    pts.push(`L ${(mid - 16).toFixed(1)} ${y0.toFixed(1)}`);
    pts.push(`L ${(mid - 9).toFixed(1)} ${y0.toFixed(1)}`);
    pts.push(`L ${(mid - 5).toFixed(1)} ${(y0 + 7.0 * amp).toFixed(1)}`);
    pts.push(`L ${mid.toFixed(1)} ${(y0 - 34.0 * amp).toFixed(1)}`);
    peaks.push(mid);
    pts.push(`L ${(mid + 5).toFixed(1)} ${(y0 + 13.0 * amp).toFixed(1)}`);
    pts.push(`L ${(mid + 9).toFixed(1)} ${y0.toFixed(1)}`);
    pts.push(`L ${(mid + 16).toFixed(1)} ${y0.toFixed(1)}`);
    pts.push(`L ${(mid + 22).toFixed(1)} ${(y0 - 8.5 * amp).toFixed(1)}`);
    pts.push(`L ${(mid + 29).toFixed(1)} ${y0.toFixed(1)}`);
  }
  pts.push(`L ${xEnd.toFixed(1)} ${y0.toFixed(1)}`);
  return { d: pts.join(" "), peaks };
}

function renderPulseSvg(vital, dark) {
  const p = dark
    ? {
        ink: "#F0F3F8",
        muted: "#7D8590",
        hairline: "#2A313D",
        accent: "#A9C6F5",
        accentBright: "#D8E7FF",
        accentDim: "#3B5278",
      }
    : {
        ink: "#11131A",
        muted: "#656D76",
        hairline: "#D8DEE6",
        accent: "#3D5A80",
        accentBright: "#243B59",
        accentDim: "#9FB2CC",
      };

  const status = String(vital.status || "asleep").toLowerCase();
  const lang = String(vital.lang || "").trim();
  const kpm = clampInt(vital.kpm, 0, 600, 0);
  const bpm = clampInt(vital.bpm_equiv, 40, 180, 72);
  const cpu = clampInt(vital.cpu_pct, 0, 100, 0);
  const localTime = String(vital.local_time || "");

  const { d, peaks } = buildEkgPath(status, bpm);
  const sweepDur = Math.max(1.8, Math.min(5.5, 220.0 / Math.max(40, bpm)));

  let statusText = "";
  if (status === "asleep") {
    statusText = ["asleep", "no recent signal", localTime].filter(Boolean).join(" · ");
  } else if (status === "idle") {
    statusText = ["awake", "idle", `cpu ${cpu}%`, localTime].filter(Boolean).join(" · ");
  } else {
    const langPart = lang ? `coding ${lang}` : "coding";
    const kpmPart = kpm > 0 ? `${kpm} kpm` : `${bpm} bpm`;
    statusText = ["awake", langPart, kpmPart, `cpu ${cpu}%`, localTime].filter(Boolean).join(" · ");
  }

  let ticksSvg = "";
  if (!dark) {
    const ticks = [];
    for (let tx = 56; tx <= 864; tx += 27) {
      const hLine = (tx - 56) % 108 === 0 ? 22 : 10;
      ticks.push(`<line x1="${tx}" y1="${58 - hLine}" x2="${tx}" y2="${58 + hLine}"/>`);
    }
    ticksSvg = `<g stroke="${p.hairline}" stroke-width="0.7" opacity="0.85">${ticks.join("")}</g>`;
  }

  let traceCol = p.ink;
  let highlight = "";
  let dotCls = "";
  const dotCol = status !== "asleep" ? (dark ? p.accentBright : p.accent) : p.muted;
  let css = `.mono { font-family: ${MONO_FONT}; }`;

  if (dark) {
    traceCol = p.accentDim;
    highlight = `<path class="ekg-sweep" d="${d}" fill="none" stroke="${p.accentBright}" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="140 980"/>`;
    dotCls = status !== "asleep" ? ' class="live-dot"' : "";
    const beatDur = Math.max(0.7, 60.0 / Math.max(45, bpm)).toFixed(2);
    css += `
      @keyframes ekgSweep { from { stroke-dashoffset: 1120; } to { stroke-dashoffset: 0; } }
      @keyframes dotBeat { 0%, 100% { opacity: 0.35; transform: scale(0.85); } 25% { opacity: 1.0; transform: scale(1.2); } }
      .ekg-sweep { animation: ekgSweep ${sweepDur.toFixed(2)}s linear infinite; }
      .live-dot { animation: dotBeat ${beatDur}s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
    `;
  } else if (peaks.length) {
    const py = 58.0 - (status !== "idle" ? 34.0 : 22.1);
    highlight = peaks.map((rx) => `<circle cx="${rx.toFixed(1)}" cy="${py.toFixed(1)}" r="1.9" fill="${p.accent}"/>`).join("");
  }

  const summaryY = 112.0;
  const dotX = 460.0 - statusText.length * 3.15 - 12.0;

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 128" width="100%" role="img" aria-label="Vital signs: ${esc(statusText)}">
<style>${css}</style>
${ticksSvg}
<line x1="56" y1="58" x2="864" y2="58" stroke="${p.hairline}" stroke-width="0.7" opacity="0.65"/>
<path d="${d}" fill="none" stroke="${traceCol}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
${highlight}
<circle${dotCls} cx="${dotX.toFixed(1)}" cy="${(summaryY - 3.5).toFixed(1)}" r="3.0" fill="${dotCol}"/>
<text x="464" y="${summaryY.toFixed(1)}" text-anchor="middle" class="mono" font-size="10.5" letter-spacing="0.4" fill="${p.muted}">${esc(statusText)}</text>
</svg>`;
}

async function readVital(env) {
  const raw = await env.VITAL_KV.get("latest");
  if (!raw) {
    return { status: "asleep", lang: "", kpm: 0, bpm_equiv: 60, cpu_pct: 0, local_time: "", updated_at: null };
  }
  let data;
  try {
    data = JSON.parse(raw);
  } catch {
    return { status: "asleep", lang: "", kpm: 0, bpm_equiv: 60, cpu_pct: 0, local_time: "", updated_at: null };
  }
  const updatedMs = data.updated_at ? Date.parse(data.updated_at) : 0;
  if (!updatedMs || Date.now() - updatedMs > STALE_AFTER_MS) {
    return { ...data, status: "asleep", kpm: 0 };
  }
  return data;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (request.method === "POST" && url.pathname === "/beat") {
      const auth = request.headers.get("Authorization") || "";
      if (!env.BEAT_TOKEN || auth !== `Bearer ${env.BEAT_TOKEN}`) {
        return new Response("Unauthorized", { status: 401 });
      }
      let payload;
      try {
        payload = await request.json();
      } catch {
        return new Response("Bad JSON", { status: 400 });
      }

      const allowedStatus = new Set(["coding", "idle", "deep_night", "asleep"]);
      const status = allowedStatus.has(payload.status) ? payload.status : "coding";
      const record = {
        status,
        lang: String(payload.lang || "").slice(0, 16),
        kpm: clampInt(payload.kpm, 0, 600, 0),
        bpm_equiv: clampInt(payload.bpm_equiv, 45, 180, 72),
        cpu_pct: clampInt(payload.cpu_pct, 0, 100, 0),
        local_time: String(payload.local_time || "").slice(0, 20),
        updated_at: new Date().toISOString(),
      };
      await env.VITAL_KV.put("latest", JSON.stringify(record));
      return new Response(JSON.stringify({ ok: true, record }), {
        headers: { "Content-Type": "application/json" },
      });
    }

    if (request.method === "GET" && (url.pathname === "/pulse-dark.svg" || url.pathname === "/pulse-light.svg")) {
      const dark = url.pathname === "/pulse-dark.svg";
      const vital = await readVital(env);
      const svg = renderPulseSvg(vital, dark);
      return new Response(svg, {
        headers: {
          "Content-Type": "image/svg+xml; charset=utf-8",
          "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
          "Pragma": "no-cache",
          "Expires": "0",
          "ETag": `"${Date.now()}"`,
        },
      });
    }

    if (request.method === "GET" && url.pathname === "/status.json") {
      const vital = await readVital(env);
      return new Response(JSON.stringify(vital), {
        headers: {
          "Content-Type": "application/json; charset=utf-8",
          "Cache-Control": "no-cache, no-store, max-age=0",
          "Access-Control-Allow-Origin": "*",
        },
      });
    }

    return new Response("Not Found", { status: 404 });
  },
};
