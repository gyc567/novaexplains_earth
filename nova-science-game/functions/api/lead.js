// Cloudflare Pages Function: POST /api/lead
// Stores founding-list leads in D1 (binding: DB). Without D1 bound, returns ok
// so the page still works during validation; bind D1 before collecting real leads.
export async function onRequestPost({ request, env }) {
  let body;
  try { body = await request.json(); } catch { return Response.json({ ok: false, error: 'bad json' }, { status: 400 }); }
  const email = String(body.email || '').slice(0, 200);
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return Response.json({ ok: false, error: 'bad email' }, { status: 400 });
  const price = String(body.price || '').slice(0, 20);
  const occasion = String(body.occasion || '').slice(0, 60);
  const age = String(body.age || '').slice(0, 4);
  const badge = String(body.badge || '').slice(0, 8);
  if (env.DB) {
    await env.DB.prepare(
      'INSERT INTO leads (email, price, occasion, age, badge, created_at) VALUES (?, ?, ?, ?, ?, ?)'
    ).bind(email, price, occasion, age, badge, new Date().toISOString()).run();
  }
  return Response.json({ ok: true, stored: Boolean(env.DB) });
}
