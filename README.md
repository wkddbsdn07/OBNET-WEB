# /_> SLASH

**Beyond Automation.** SLASH presents the Shorts renderer, catalog maintenance workflows, site health monitor, and an optional AI draft step.

[SLASH website](https://wkddbsdn07.github.io/SLASH-WEB/) · [Product catalog](https://wkddbsdn07.github.io/SLASH-WEB/catalog.html) · [Privacy & Disclosure](https://wkddbsdn07.github.io/SLASH-WEB/privacy.html)

The site consists of static HTML and CSS with no build step. The original OBNOTE product catalog lives at `catalog.html`. Both `/?code=1001` and `/index.html?code=1001` open the catalog with the requested product code. Page links, stylesheets, and local images resolve relative to the document so the same files work under the [GitHub Pages repository prefix](https://wkddbsdn07.github.io/SLASH-WEB/).

## Current architecture

- **GitHub Pages:** hosts the SLASH homepage, product catalog, and privacy notice. GitHub Pages is the working origin for product links.
- **Supabase (Seoul project `bidcctugofnvfilywick`):** authoritative product database.
- **Public visitors:** read published products only, using a publishable key. Row-level security (RLS) denies public changes.
- **Product administrators:** add, edit, or delete via privileged backend APIs only. The static website contains **no secret credentials**.
- **`products.json`:** legacy demo backup, **not the active catalog**. Changing it will no longer update the website.
- **`scripts/add_product.py`:** previous JSON-only numbering tool, kept for history/testing; do not use it to publish new products.

## Product management: first-time GitHub setup

The database and protected CRUD RPC function `public.obnote_manage_product` are installed and passed a create/edit/delete smoke test. GitHub Actions management workflows require one GitHub repository secret **before they can run**:

1. Open [OBNOTE Supabase API Keys](https://supabase.com/dashboard/project/bidcctugofnvfilywick/settings/api-keys). Create or obtain a server-side **secret key** (`sb_secret_...`, not a publishable key).
2. Open [Add GitHub Actions secret](https://github.com/wkddbsdn07/SLASH-WEB/settings/secrets/actions/new).
3. Set **Name** to `OBNOTE_SUPABASE_SECRET_KEY` and **Secret** to the server-side secret key; save it.

**Never paste the secret into chat, README, a commit, website JavaScript, or GitHub workflow inputs.** Keep it only in GitHub Actions Secrets or a secure backend credential store.

## Add / edit / delete from phone or browser

Once the secret is configured:

- **Add:** [Add OBNOTE product](https://github.com/wkddbsdn07/SLASH-WEB/actions/workflows/add-product.yml) → Run workflow. Enter name, description and optional fields. The server generates a sequential unique product code.
- **Edit:** [Edit OBNOTE product](https://github.com/wkddbsdn07/SLASH-WEB/actions/workflows/edit-product.yml) → Run workflow. Supply code, a field, and new value. Change one field per run. For `features`, separate items with `|`. Set `published` to `false` to hide an item.
- **Delete:** [Delete OBNOTE product](https://github.com/wkddbsdn07/SLASH-WEB/actions/workflows/delete-product.yml) → Run workflow. Supply the code; deletion permanently removes the database item.

Updates appear through the Supabase Data API without a GitHub Pages rebuild. Editing an item to `is_demo=true` while it has price/purchase URL requires clearing those fields first. Demo products do not expose live purchase links or verified prices.

**Status:** The backend and GitHub Actions secret were tested with a temporary unpublished product: create, edit and delete all passed. Individual add/edit/delete buttons are operational workflows; actual real-product registration requires verified product information.

## Code and database security

Database DDL: `supabase/schema.sql` and `supabase/product-management.sql`; initial demo import: `supabase/seed-demo.sql`. The management RPC is `SECURITY INVOKER` and executable only by `service_role`. A dedicated internal sequence allocates product codes without collisions. Do not expose service-role/secret keys to site visitors.

**Testing:** Run `python3 -m unittest discover -s tests -v` with Pillow, DejaVu Sans and FFmpeg installed. CI uses Pillow 11.3.0 and imageio-ffmpeg 0.6.0. The offline suite renders and decodes a fixture MP4, checks catalog and management behavior, and mocks the paid API. Database-level create/edit/delete and role privilege tests were also run separately.

This GitHub Pages deployment is a non-commercial demo. Check hosting and affiliate program terms before commercial use.

## Duplicate listing protection

Supabase now enforces uniqueness for **product names** and **seller URLs**, for both additions and edits. These are atomic database unique indexes, so concurrent submissions cannot create an exact normalized duplicate. SQL is in `supabase/prevent-duplicate-products.sql`. A duplicate submission fails with a friendly **DUPLICATE NAME** or **DUPLICATE SELLER LINK** message in GitHub Actions.

Normalization: names ignore casing, leading/trailing spaces, and repeated whitespace. Seller URLs ignore casing, fragments (`#...`) and trailing slashes. Query parameters (`?...`) remain significant, so tracking-URL variants and differently named listings may still need human review. Blank seller URLs are allowed. Product codes stay unique using the existing primary key.

## Stock / price review dates and history

The site displays administrator-reported stock status (`unknown`, `in_stock`, `out_of_stock`, or `preorder`) and recorded review dates. Admins update the `stock_status` or `price` field from the Edit OBNOTE product workflow. Changes to price, currency or stock status are archived in the private `obnote_internal.product_change_history` table; visitors cannot read that history.

The [daily audit](.github/workflows/audit-catalog.yml) runs at **09:07 KST** and flags real published listings with missing or older-than-seven-day review timestamps. It does **not** access seller websites and cannot verify live price or inventory. The four demo items are excluded from audits.

## SLASH Shorts previews

[Render SLASH Shorts template](.github/workflows/render-short.yml) accepts a published product code. Each five-scene preview uses a native 1080×1920 black canvas, the approved SLASH wordmark, the “Beyond Automation.” opening and a final catalog link. Fictional demos carry a disclosure on every scene. The description links directly to the product on GitHub Pages, for example [demo code 1001](https://wkddbsdn07.github.io/SLASH-WEB/?code=1001).

The seven-day `slash-shorts-preview` artifact contains the narrated and silent MP4s, narration JSON, SRT captions, and YouTube title and description text. The renderer uses deterministic catalog copy and offline eSpeak NG speech. The existing `obnote-*` filenames support current callers.

The **Add OBNOTE product** workflow invokes the reusable renderer when its `render_draft` option is enabled. [Verify SLASH auto-draft pipeline](.github/workflows/verify-reusable-render.yml) exercises the same interface with demo code 1001. Both paths generate the standard preview only.

For a separate GPT-4o mini text draft, manually run **Render SLASH Shorts template** and select `generate_openai_draft` (off by default). Only the opted-in generator step receives the dedicated Actions secret `SLASH_OPENAI_API_KEY`. The generator checks that the requested catalog row is published and explicitly non-demo before making one paid request. Review the copy in the run summary. The workflow keeps the review JSON outside the preview artifact and does not publish to YouTube. [Draft details and local usage](docs/openai-copy.md) · [Project roadmap](ROADMAP.md)

## Failure handling

The public catalog fetcher uses [temporary-error retries](scripts/catalog_http.py) for HTTP 408/429/5xx and network outages. Permission and missing-item errors do not retry. Failed jobs show GitHub Actions errors and logs.

[Notify OBNOTE workflow failure](.github/workflows/notify-failure.yml) observes failures of the core product, Shorts and freshness workflows. If the optional secret `OBNOTE_DISCORD_WEBHOOK` is set in **GitHub Actions Secrets**, a simple message with the failed Actions run link can also be sent to Discord. Without that secret, no external alert is sent. A Discord webhook secret must **never** be committed or pasted into the public site.

These are **drafts and diagnostics**, not automatic advertising or monetization.

## Branded address health monitoring

The monitor targets **https://slash-agent.vercel.app/**.

The branded host uses an external rewrite and must point to the current `SLASH-WEB` GitHub Pages path, not the former `OBNET-WEB` path. Generated Shorts link directly to GitHub Pages.

[Check OBNOTE site health](.github/workflows/site-health.yml) runs daily at approximately **09:17 KST** and can also be run manually. It checks:
- The branded homepage contains the SLASH identity, Projects section, and catalog link.
- The catalog page contains the product search form, collection, and detail dialog.
- The privacy page is available.
- The public read-only Supabase products API responds successfully.

The status monitor does not read or edit private customer data, and does not need administrator credentials. Failures appear in GitHub Actions and feed the optional [failure notification](.github/workflows/notify-failure.yml) workflow.
