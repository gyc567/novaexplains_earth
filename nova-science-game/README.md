# Nova Science Mission — personalized science mini-game (validation page)

Standalone directory for the Nova customizable science game, kept separate from
the video pipeline in this repo. Audience: US parents who watch
[@novaexplains_earth](https://www.tiktok.com/@novaexplains_earth)
(87% age 35+, 64% female, 92.5% US as of 2026-12-28).

## What it is

A parent enters the child's first name, age, an explorer badge, and a sealed
secret message. The child plays 3 free science levels with their name in the
questions (black hole, blue-whale heart, Moon jump). Levels 4–5 and the sealed
message stay locked; "Unlock" collects email + price intent
($6.99 / $9.99 / $14.99 / free-only) + occasion. **No real payment is taken** —
this page validates demand before building the full game.

Funnel events (`view → start → complete3 → unlock_click → lead`) are posted to
`/api/event` and `/api/lead`.

## Layout

```
nova-science-game/
  public/index.html      # the whole game (no build step, no dependencies)
  functions/api/lead.js  # Cloudflare Pages Function: founding-list leads
  functions/api/event.js # Cloudflare Pages Function: funnel events
  schema.sql             # D1 tables: leads, events
  wrangler.toml          # Pages config + D1 binding (commented until created)
```

Nova character art lives in the repo root (`alien-three-view.webp`,
`characters/`) — reference it from the page when wiring final art; the
validation page ships without binary assets so it stays a text-only push.

## Deploy to Cloudflare (planned)

Target: **Cloudflare Pages** (static page + Pages Functions), data in **D1**.

1. Create the D1 database and apply the schema:
   ```bash
   npx wrangler d1 create nova-science-game
   npx wrangler d1 execute nova-science-game --remote --file=schema.sql
   ```
2. Paste the returned `database_id` into `wrangler.toml` and uncomment the
   `[[d1_databases]]` block.
3. Deploy (either way):
   - Git integration: Cloudflare dashboard → Workers & Pages → Create → Pages →
     Connect this repo, root directory `nova-science-game`, build command
     *(none)*, output directory `public`.
   - CLI: `npx wrangler pages deploy public --project-name nova-science-game`
     (run from this directory so `functions/` is picked up).
4. Bind D1 in the Pages project settings if not using `wrangler.toml`
   (Settings → Functions → D1 database bindings, variable name `DB`).
5. Custom domain + the TikTok bio link point here once live.

Until D1 is bound, the API functions return `ok` without storing, so the page
never breaks — but leads are only kept after step 1–2. Do not drive real
traffic before D1 is bound.

## Validation rules

- Success signal: unlock-click rate and price-intent mix, not raw views.
- No child photos, no full names, no payment on this page.
- Science facts must stay checkable; Nova art must match the fixed character
  template in this repo (no drift).
