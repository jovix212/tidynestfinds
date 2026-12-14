# Tidy Nest Finds: Pinterest content engine

**Niche:** small-space home organizing (closets, kitchens, fridges, bathrooms, drawers, small apartments), aimed at Pinterest's US audience.
**Earns from:** Amazon US Associates (pending Jx's choice).

## How it works
1. `data/guides.json` holds 6 guides with 30 products (the shortlist) and 5 pin headlines each.
2. `python3 build.py` makes:
   - repo root (`index.html`, `guides/`, `privacy.html`): a small website with one guide page per topic. Each product has an Amazon link carrying our tracking ID, plus the affiliate disclosure and a privacy page.
   - `pins/`: 60 pin images (1000x1500).
   - `out/pins_1.csv`: Pinterest's bulk-upload file, with every pin already scheduled.
3. Pins link to our guide pages, and the guide pages link to Amazon. That's the setup Pinterest trusts most, and it means we never use Amazon's product photos (Amazon doesn't allow that).

## Posting schedule (built in)
- Week 1: 5 pins/day. Week 2: 8/day. After that: 12/day. Ramping up slowly keeps a new account from being flagged as spam.
- Times are aimed at US evenings and lunchtimes.
- The same guide never posts twice in a row.

## How pins get posted
The CSV is uploaded once in Pinterest: Settings > Import content > Upload .csv (up to 200 pins per file, desktop only), and Pinterest's own scheduler posts each pin at its time. Doing it this way doesn't need Pinterest's developer API, which requires a separate app review.

## What still needs filling in (config.json)
- `amazon_tracking_id`: Jx's Amazon Associates tracking ID (e.g. `tidynest-20`). It isn't secret.
- `site_base_url`: where the site is hosted (the plan is free GitHub Pages).
- `pinterest_verify_meta`: the meta tag Pinterest gives when you claim the website.

## Improving each week
- Check Pinterest Analytics for the pins with the most outbound clicks.
- Write more headlines like the winners, add products to the guides that win, and drop the weak ones.
- Next upgrade: real lifestyle photos in place of text-only designs.
