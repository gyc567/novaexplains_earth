// Cloudflare Pages Function: POST /api/event — funnel events (view/start/complete3/unlock_click)
export async function onRequestPost({ request, env }) {
  let body;
  try { body = await request.json(); } catch { return Response.json({ ok: false }, { status: 400 }); }
  const event = String(body.event || '').slice(0, 40);
  if (!['view', 'start', 'complete3', 'unlock_click'].includes(event)) return Response.json({ ok: false }, { status: 400 });
  if (env.DB) {
    await env.DB.prepare('INSERT INTO events (event, meta, created_at) VALUES (?, ?, ?)')
      .bind(event, JSON.stringify(body).slice(0, 500), new Date().toISOString()).run();
  }
  return Response.json({ ok: true, stored: Boolean(env.DB) });
}
