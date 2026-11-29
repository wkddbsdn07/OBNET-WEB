# OBNOTE Project Roadmap

**Status:** 17 / 41 checklist items complete (41.5%) as of November 29, 2026.

This is a prototype roadmap. Done means the core function has been built and tested, or explicitly confirmed by the project owner where noted; this does not mean commercial readiness or that real product content has been licensed. Unchecked items may be partially implemented.

## Operating direction

- Use Shorts for discovery and website traffic, and original long-form IT/desk-tech videos for additional advertising opportunities. The current revenue model is YouTube advertising and website AdSense only, subject to eligibility and approval. Affiliate/partner programs, commission tracking, referral codes and sponsored contracts are out of scope. Ordinary non-affiliate seller links may remain for informational purposes.
- Use n8n and deterministic Python/FFmpeg jobs for scheduling, data handling and rendering. Call a low-cost LLM API directly for product selection and writing; keep Hermes optional for development, troubleshooting and maintenance, not a production runtime dependency.
- Start with low operating costs, validate real audience demand and scale only when results justify the cost. Treat revenue projections as estimates, not guarantees.
- This roadmap is the shared source of truth for developers and agents. Read the latest `main` version before planning work; check existing implementations first, preserve completed functionality, and update checklist status only when supported by evidence. Reading this file does not itself trigger execution.

## Asset rights and editorial policy

- External photos, video clips, music and other creative assets must be explicitly licensed under [CC BY 2.0 Generic](https://creativecommons.org/licenses/by/2.0/) by a verified rights holder. Original OBNOTE-created material is also allowed. Reject ambiguous, unverified, differently licensed or unlicensed external material; do not assume a publicly visible asset is reusable.
- Record asset title (if supplied), creator, original source URL, license URL, date checked, evidence of the license and modifications. Include appropriate attribution and change notices in each video's description and on relevant website pages. Do not retrieve assets in violation of source-platform terms.
- A CC license does not automatically clear third-party music, footage, privacy, personality or trademark rights. Reject assets with unresolved rights or misleading endorsement implications.
- Add substantial original analysis, comparison or educational explanation to each video. Do not simply reupload clips or mass-produce minimally varied templates. Copyright permission and [YouTube monetization eligibility](https://support.google.com/youtube/answer/1311392) are separate requirements.
- Do not claim advertising approval or revenue until verified. Follow applicable platform, account and legal requirements.

## 1. Foundation — 3 / 3

- [x] Create the OBNOTE YouTube channel
- [x] Choose channel name, logo, and banner
- [x] Choose IT gadgets + innovative desk-tech category

## 2. Website — 5 / 6

- [ ] Migrate to Next.js — optional; current static website works
- [x] Product code search
- [x] Product photo, description, price, and optional seller-link UI
- [x] Mobile layout verification
- [x] Privacy / affiliate disclosures
- [x] Vercel branded production address (`https://obnote.vercel.app/`) proxied to GitHub Pages; GitHub repository and username unchanged

## 3. Product management — 4 / 5

- [x] Automatic sequential product codes in Supabase
- [x] Supabase product database and read-only public API
- [x] Server-side product add / edit / delete
- [x] Atomic duplicate-name and duplicate-seller-link prevention
- [ ] Verify actual seller stock and price changes automatically. **Partially built:** administrator-reported stock/price, private change history, and scheduled stale-record audit. No actual third-party seller check until real approved seller URLs and reliable integration exist.

## 4. Shorts content — 4 / 7

- [x] Branded 1080×1920 silent video template renderer
- [x] Automatic fact-limited English script + subtitle text generator — deterministic template (AI writing upgrade is pending)
- [ ] Collect and verify CC BY 2.0 product photos/video assets (or use original OBNOTE-created visuals), with a source and license evidence record for each external asset.
- [x] Automatically synthesize original offline English TTS, scene-embedded captions, 1080×1920 MP4 and separate SRT
- [x] Show product number on final Shorts scene
- [ ] Generate complete creator/source/license attribution and modification notices in video descriptions and relevant website pages; clearly distinguish factual product information from original commentary.
- [ ] Integrate ElevenLabs for higher-quality English narration, retaining offline TTS as a low-cost fallback.

## 5. Automation — 0 / 8

- [ ] Integrate a low-cost LLM API directly for product selection, fact-limited English scripts, titles and descriptions, with structured outputs and token limits. No Hermes/Codex subscription dependency for routine production.
- [ ] Implement n8n orchestration of the existing product-management API, video generation and publishing steps, using secure backend credentials.
- [ ] Produce fully verified real-product videos. **Partially implemented:** successful registration now automatically invokes the draft-render workflow using the new product code; tested reusable renderer with fictional demo entries.
- [ ] Add a fail-closed asset-rights validation step before rendering/publishing: reject missing CC BY 2.0 evidence, unresolved third-party rights and missing attribution; route uncertain cases to review.
- [ ] Add an editorial originality and factual-quality check before publication; reject minimally modified compilations, repetitive low-value output and unsupported product claims.
- [ ] Automatically upload videos to YouTube (requires authorized channel connection and successful rights/editorial checks)
- [ ] Implement retries and alerting for the full publication pipeline. **Partially implemented:** public catalog API retries transient failures, Actions logs errors, and an optional Discord failure webhook is supported; actual YouTube publishing is not connected.
- [ ] Schedule real product video creation and publication

**Already automated:** GitHub Actions daily review-date audit (09:07 KST), auto-generated private video drafts after new product registration, reusable rendering workflow tests, and basic network retries. These do **not** imply unattended YouTube publishing.

## 6. Long-form content — 0 / 5

- [ ] Plan original English long-form IT and desk-tech content (e.g. curated product comparisons and explainers) using verified facts; do not claim hands-on testing unless actually performed.
- [ ] Generate structured long-form scripts, chapters and video metadata with the direct LLM API.
- [ ] Build a 16:9 FFmpeg rendering pipeline with verified CC BY 2.0 or original visuals, original narration and subtitles.
- [ ] Generate matching thumbnails and accurate product-code links with appropriate disclosures.
- [ ] Test the complete long-form pipeline with real verified products, including editorial quality, rights, factual accuracy and publishing readiness.

## 7. Analytics and monetization — 1 / 7

- [ ] PostHog analytics with transparent privacy disclosures
- [ ] YouTube views / incoming traffic analytics
- [x] Website AdSense setup / site verification code added (owner-confirmed setup and November 21 commit; approval, active ad serving and payouts not independently verified).
- [ ] Verify website AdSense approval and ad serving, YouTube Partner Program eligibility, compliant account arrangements and actual payouts separately; follow age, guardian and platform requirements.
- [ ] Use verified popular products to inform future content
- [ ] Implement monthly operating-cost limits and tracking for LLM tokens, TTS, hosting and rendering; stop or defer paid jobs when their budget is exhausted.
- [ ] Track Shorts and long-form revenue separately, plus site ads; calculate actual break-even views and net operating results before increasing production.

## Verified building blocks

- [Public OBNOTE address](https://obnote.vercel.app/) — Vercel reverse-proxies GitHub Pages to keep the website current without changing the GitHub username. The site reads published Supabase products.
- [Product administration](.github/workflows/add-product.yml), [edit](.github/workflows/edit-product.yml), [delete](.github/workflows/delete-product.yml) — secret-backed actions.
- [Daily price/stock record audit](.github/workflows/audit-catalog.yml) — verifies **review dates**, not real-time seller stock.
- [Branded narrated video + subtitles + YouTube metadata drafts](.github/workflows/render-short.yml) — generates downloadable MP4, SRT, original script and metadata draft files; no YouTube upload.
- [Tests](.github/workflows/test-product-codes.yml) — catalog, UI script syntax, stock audit, and narration tests.

**Safety:** No real product claims, prices, licenses, attribution evidence or ad income should be invented. Do not enroll in or activate affiliate programs under this roadmap. The 1001–1004 items remain fictional demos. Administrative keys are stored only in GitHub Actions Secrets, never in the website.

## Live deployment and monitoring

- Brand URL `https://obnote.vercel.app/` is a verified production Vercel reverse proxy.
- The initial proxy served a static placeholder at the root because Vercel prioritizes `index.html` over rewrites. A new deployment without a local `index.html` fixed this. The [site health run](https://github.com/wkddbsdn07/OBNET-WEB/actions/runs/43706671880) verified the actual product search form, privacy notice, and read-only Supabase API.
- [Daily production health workflow](.github/workflows/site-health.yml) checks actual web page content at approximately 09:17 KST. GitHub scheduled execution may be delayed.
