# Safe Deployment & Rollback Strategy (Part A Bonus)

How to release updates to the Daily Brew product page and dynamic offer banner safely on a live D2C storefront:

1. **Development Environment:** Author changes locally on a dedicated Git feature branch (`git checkout -b feat/new-cold-brew`), verify JSON schema validity, and run `pytest -v`.
2. **Configuration Validation:** Validate `data/products/*.json` and `config/offers.json` (valid ISO-8601 dates with timezone offsets, non-negative prices where `price <= mrp`, and valid image paths) in CI before merge.
3. **Staging & Preview Testing:** Deploy to a password-protected staging URL identical to production. Preview active, upcoming, and expired offer states by testing `get_active_offer(..., now=...)`.
4. **Mobile & Cross-Browser QA:** Verify layout at **375 px** (mobile), **768 px** (tablet), and **1280 px** (desktop) in Chrome/Safari DevTools—checking image aspect ratios, sticky header height, FAQ accordions, and RTL Arabic alignment (`?country=uae&lang=ar`).
5. **Git Version Control & Backup Strategy:** Tag every production release (`git tag v1.x.y`) and snapshot configuration/database files before deploying.
6. **Gradual Release (Canary / Feature Flag):** Roll out new product pages or high-discount banners behind a feature flag or `enabled: false -> true` toggle in `config/offers.json` (or 10% -> 50% -> 100% traffic split via reverse proxy/CDN).
7. **Post-Release Monitoring:** Watch HTTP 4xx/5xx rates, page load latency, broken-asset 404s, and offer-code redemption logs for the first 30 minutes after release.
8. **Instant Rollback Procedure:**
   - **Banner issue:** Flip `"enabled": false` in `config/offers.json` and reload config—takes < 10 seconds with zero code redeploy.
   - **Template/code regression:** Revert to the previous Git release tag (`git revert` or redeploy previous build artifact) and verify `/` and `/products/<slug>` return HTTP 200.
