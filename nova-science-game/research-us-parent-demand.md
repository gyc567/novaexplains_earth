# Nova × virtual products: US parent demand research (2026-12-28)

Question: how does the existing Nova science account (@novaexplains_earth)
combine with virtual products — online games, image/avatar customization,
custom courses? What do US buyers actually pay for?

## Audience reality

Nova's audience is not children. TikTok Studio read on 2026-12-28:
13 followers, 974 plays across 8 episodes; viewers are **87% age 35+,
64% female, 92.5% US**. That is a parent audience. US parents pay for
tools, ritual/gift moments, and keepsakes for their kids — not for raw
knowledge.

## Four lanes, ranked by fit with Nova

### 1. Personalized science mini-game (chosen, validation page live)

Child's name + avatar/badge inside a short science game; finishing unlocks
a sealed message from the parent. Sell it as a **birthday/holiday gift**,
one-time $6.99–14.99, not as a course subscription: Khan Academy Kids is
100% free with no ads or subscriptions for ages 2–8
(https://hearsmart.org/best/best-online-learning-for-kids), and Prodigy
Core membership is $58.95/year per child
(https://www.edutrion.com/blog/best-educational-games-for-kids).
A subscription fight against free incumbents loses; a gift moment does not
compete with them. The existing personalized-birthday-game pipeline is the
same shape, with Nova as the companion character.

Status: validation page built and deployed —
https://nova-science-game.pages.dev (code in this directory, Cloudflare
Pages + D1). It collects email + price intent ($6.99/$9.99/$14.99/free-only)
+ occasion; no real payment. Bio link added to @novaexplains_earth
(2026-12-28; plain text in bio until the account passes TikTok's link
threshold for a clickable Website field).

### 2. Personalized child storybook / avatar

Etsy personalized children's books sell at $18–58 (photo-based custom
character, name throughout the story), e.g.
https://www.etsy.com/listing/4374661718/custom-kids-story-book-from-photo-custom
and category pages showing $9.99–42.93 price points
(https://www.etsy.com/market/custom_book_4_year_old).
Nova version: "your child explores inside a whale with Nova."
Caveats: child photos need parent consent + AI disclosure; some sellers
already market "made by humans, not AI" against AI books
(https://www.etsy.com/listing/1824752605/new-dad-gift-first-christmas-as-dad),
so positioning must avoid that fight. Natural upsell after the game.

### 3. Parent science activity pack (planner / worksheets)

Homeschool printables have real volume — one Etsy shop at 103,348 sales
(https://www.etsy.com/shop/PrintableDandelion) — but unit prices are
crushed to $1–2; bundles reach $10–25
(https://anlyzo.com/blog/best-printables-to-sell-on-etsy).
Fit: lead magnet, not main revenue. One free activity page per Nova
episode; paid pack sold off-platform.

### 4. Custom courses (last)

Parents do pay for education, but courses need trust and credentials.
At 13 followers, sell gifts and tools first to earn trust; courses are an
upsell, not the entry product.

Not revived: custom pet portraits have strong data (mini custom watercolor
pet portrait, 47,944 units at $26.25 on Etsy, Alura snapshot 2026-10-17 via
https://www.accio.com/wow/business-best-selling-digital-prints-on-etsy.html),
but the pet-portrait POD line was closed by decision on 2026-12-19.

## Funnel

Nova video ending keeps one action only: "link in bio — play a free game
with your child's name" → free 3-level preview → unlock full mission +
sealed message (paid, off TikTok) → storybook upsell. Video creates the
parent's emotional projection; checkout happens off-platform
(TikTok Shop US does not sell digital goods by default; Virtual Goods is
invite-only).

## Validation rules

- Judge by unlock-click rate and price-intent mix, not raw views.
- No child photos, no full names, no payment on the validation page.
- Science facts stay checkable; Nova art follows the fixed character
  template in this repo.
