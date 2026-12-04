/**
 * PulseBeat Physics — 0đ Exact-Second 24/7 Cloudflare Cron Dispatcher
 *
 * Trigger: "0,30 * * * *" (every 30 minutes UTC on Cloudflare Edge)
 * Dispatches GitHub Actions `workflow_dispatch` on exact US Prime Time slots:
 *   13:00 UTC (08:00 AM EST / 20:00 VN) -> Slot 1 (full_50s shatter_rings)
 *   16:00 UTC (11:00 AM EST / 23:00 VN) -> Slot 2 (ultra_5s color_race)
 *   18:30 UTC (01:30 PM EST / 01:30 VN) -> Slot 3 (full_50s growing_ball)
 *   21:00 UTC (04:00 PM EST / 04:00 VN) -> Slot 4 (ultra_5s shatter_rings)
 *   00:00 UTC (07:00 PM EST / 07:00 VN) -> Slot 5 (full_50s duplicating_balls)
 *   03:00 UTC (10:00 PM EST / 10:00 VN) -> Slot 6 (ultra_5s growing_ball)
 *   11:30 UTC (06:30 AM EST / 18:30 VN) -> Daily A/B Analytics Sync
 */

const REPO = "lehunghup6-lang/pulsebeat-physics-youtube";

const PRODUCTION_SLOTS_UTC = {
  "13:00": "1",
  "16:00": "2",
  "18:30": "3",
  "21:00": "4",
  "00:00": "5",
  "03:00": "6",
};

const ANALYTICS_UTC = "11:30";

function utcSlotKey(ms) {
  const d = new Date(ms);
  const hh = String(d.getUTCHours()).padStart(2, "0");
  const mm = d.getUTCMinutes() < 15 ? "00" : d.getUTCMinutes() < 45 ? "30" : "00";
  return `${hh}:${mm}`;
}

async function dispatchWorkflow(env, workflowFile, inputs = null) {
  const url = `https://api.github.com/repos/${REPO}/actions/workflows/${workflowFile}/dispatches`;
  const payload = inputs ? { ref: "main", inputs } : { ref: "main" };
  const resp = await fetch(url, {
    method: "POST",
    headers: {
      "Accept": "application/vnd.github+json",
      "Authorization": `Bearer ${env.GH_TOKEN}`,
      "X-GitHub-Api-Version": "2022-11-28",
      "Content-Type": "application/json",
      "User-Agent": "pulsebeat-physics-cron/1.0",
    },
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    const body = await resp.text();
    throw new Error(`GitHub dispatch ${workflowFile} failed (${resp.status}): ${body}`);
  }
  return resp.status;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    return new Response(
      JSON.stringify(
        {
          service: "pulsebeat-physics-cron",
          status: "active",
          repo: REPO,
          now_utc: new Date().toISOString(),
          production_slots_utc: PRODUCTION_SLOTS_UTC,
          analytics_utc: ANALYTICS_UTC,
          has_token: Boolean(env.GH_TOKEN),
          path: url.pathname,
        },
        null,
        2
      ),
      { headers: { "content-type": "application/json; charset=utf-8" } }
    );
  },

  async scheduled(event, env, ctx) {
    const key = utcSlotKey(event.scheduledTime || Date.now());
    const slot = PRODUCTION_SLOTS_UTC[key];

    if (slot) {
      const code = await dispatchWorkflow(env, "daily_production.yml", {
        slot,
        backend: "api",
        publish_mode: "public",
      });
      console.log(`[PulseBeat Cron] Dispatched Slot ${slot} @ ${key} UTC -> HTTP ${code}`);
      return;
    }

    if (key === ANALYTICS_UTC) {
      const code = await dispatchWorkflow(env, "weekly_analytics.yml");
      console.log(`[PulseBeat Cron] Dispatched weekly_analytics.yml @ ${key} UTC -> HTTP ${code}`);
      return;
    }

    console.log(`[PulseBeat Cron] Heartbeat @ ${key} UTC (no slot scheduled)`);
  },
};
