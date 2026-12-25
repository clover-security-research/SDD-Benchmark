# Support Center: PR descriptions (T124)

Nothing here is committed or pushed. Each PR waits for human approval before `git push` (AGENTS.md, Human Review Gates). Tasks, decisions and risks cite `tasks.md`, `research.md` and `spec.md`.

Shared review focus for every PR:

- **Toggle**: `supportCenter` (public preview, default off). With the toggle off, no new route, collector, metric, usage stat, log buffer or reconciler runs (FR-047, decision 30). `TestProvideService_ToggleOff*` checks this.
- **RBAC action-name overlap** (decision 29): org Admins hold the same action names (`support.bundles:*`, `support.publishers:manage`) as server admins. The instance route family is guarded by `middleware.ReqGrafanaAdmin` while the toggle is on, so an org admin gets 403 there. Reviewers should confirm this narrowing before the toggle goes on.
- **Known open decisions**: decision 66 is resolved by decision 81 (recipe share links have no URL on the card). Items T036, T053, T087 and T106 are written but not run, because no browser stack is installed.

---

## PR A (backend): foundation, org bundles, share links, connectivity, server log, files API, metrics, instance API

**Branch**: `support-center-pr-a` (proposed). **Base**: `main`. **Depends on**: none. PR B and PR C depend on it.

**Tasks**: T001 to T003, T006 to T024, T027 to T031, T037 to T048, T054, T056, T057, T060 to T070, T072 to T078, T081, T115 to T119, T121.

### Summary

- Toggle `supportCenter` and `[support_bundles]` settings (`log_excerpt_lines`, `share_link_ttl`, `recipe_max_duration`, `extra_endpoint_max`).
- Migrations for share links, recipe publishers, applied recipes and logging overrides (`support_center_migration.go`), with the `failure_reason` column (decision 69).
- Organization bundles at `/api/org/support-bundles`: org scope, `manifest.json`, `basic.json` with `scope`, `orgId` and `replica`.
- Share links (3 active per bundle, token hashed with SHA-256, expiry extended on download) and the unauthenticated share routes, with generic "not available" responses.
- Redaction of headers, bodies and log lines (`redact.go`), and the bounded log ring buffer (`pkg/infra/log/ringbuffer.go`).
- Connectivity collector: data source health checks and extra endpoints through a recording transport, with `coverage` markers.
- Server log excerpt collector (`server-log.txt`).
- Files API (`.../files` and `.../files/*path`) on the instance, org and public routes.
- Metrics (`metrics.go`) and usage stats (`stats.support_*`, decision 82).
- Instance API kept in format, server-admin guard (decision 29), `scope` on create responses.

### Test evidence (run on this branch)

- `go test -count=1 ./pkg/services/supportbundles/... ./pkg/infra/log/... ./pkg/setting/... ./pkg/api/frontendsettings/...` passed. The existing supportbundles tests pass unchanged (SC-008). The only test-file change to an existing file is an appended usage stats test in `metrics_test.go`.
- `TestIntegration*` in `supportbundlesimpl` and `sqlstore/migrations` passed on Postgres, MySQL and SQLite.
- `make lint-go` (scoped to the touched packages) reports 0 issues.
- `go vet` and `go build` pass on the touched packages.

### Flagged risks for security review

1. **Out-of-process plugin capture (research R6).** A gRPC data source plugin makes its own HTTP calls inside the plugin process. Grafana records only the request it sends, and the recording is marked `coverage: grafana-side` (decision 39). FR-008 and SC-003 assume full capture, so this PR does not meet "every outgoing exchange" for out-of-process plugins. The viewer shows the notice. This needs a product and security decision before public preview.
2. **Org bundles contain instance content (spec Assumptions).** FR-004 makes `basic.json` and `server-log.txt` part of every org bundle. They can hold instance-wide version, environment and log content. The archive is never shown to other orgs, but the content is instance-wide. Flagged for security review.
3. **Private-address endpoints (spec Assumptions).** Extra endpoints and data source checks run from the server (FR-012), so an admin can reach private and loopback addresses the server can reach. The bounds are 10 URLs, 15 s per endpoint, 4 in parallel, and http or https only (decision 40). Flagged for security review.
4. **Outbound transport (decision 41).** Extra endpoints use `pkg/infra/httpclient`. The alert notifier builds its client from `pkg/util/httpclient`. Proxy and TLS options must be checked to match before the toggle goes on (FR-012).
5. **Redaction (decision 44).** Credential headers, password and token query values, and key/value pairs in logs and bodies are masked. A reviewer should check the deny-list in `redact.go` against SC-009.
6. **Share links (decisions 19, 21, 26).** The token is 32 random bytes and only its SHA-256 hash is stored. The cap of 3 active links is a transaction plus a process mutex, so across replicas it is best effort (research R1). Confirm before the toggle goes on for HA installs.
7. **Replica name in instance archives (decision 47).** `basic.json` now names the replica in instance bundles too. This is a one-field change to instance output (SC-008 review).

### Known edges (not fixed)

- A share link's expiry extends on each download (FR-029). This is an explicit exception to FR-027, recorded in the spec Assumptions.

---

## PR B (backend): recipes, publishers, logging overrides and the reconciler

**Branch**: `support-center-pr-b` (proposed). **Base**: PR A. **Depends on**: PR A's migrations and org route family.

**Tasks**: T088 to T101, T107 to T112.

### Summary

- Recipe format and verification (`recipe_verify.go`): Ed25519 over canonical JSON, strict fields, key ID derived as the first 16 hex characters of SHA-256 of the public key, scope-based publisher selection, server-clock expiry (decisions 54 to 56).
- Recipe steps (`recipe_steps.go`): step limits, plain-language descriptions, one bundle step per recipe (decisions 59, 60).
- Logging level registry (`pkg/infra/log/logging_levels.go`) and the 10 s reconciler: overrides on each replica, expiry and Stop now, restart rule (decisions 57, 58).
- Due bundle steps with a lease and `bundle_uid` set once (decision 61). A lost bundle fails the recipe with a reason (decision 62).
- Publishers: built-in publisher (`publishers_builtin.go`), configured instance publishers (`recipe_publishers`, decision 76), org and instance stored publishers, and their routes (decisions 74, 75, 77, 78).
- Recipe routes: `/api/org/support-recipes` and `/api/support-recipes` (decision 71).
- Metrics: `grafana_support_recipes_applied_total` (label `publisher_type`) and the recipe usage stats.

### Test evidence (run on this branch)

- Unit tests for verify, steps, scope, reconciler, publishers and the logging registry pass (`recipe_*_test.go`, `reconciler_test.go`, `publishers_builtin_test.go`, `api_publishers_test.go`, `logging_levels_test.go`).
- `TestIntegration*` for the recipe and publisher stores passed on Postgres, MySQL and SQLite.
- `make lint-go` (scoped) reports 0 issues.

### Flagged risks for security review

1. **Process-wide recipe logging (spec Assumptions).** A logging step changes the level of the whole process, so it affects every organization. An org Admin with `support.bundles:create` can apply a recipe in their org and change logging for the whole instance for up to 1,440 minutes (`recipe_max_duration`). The bound and the Stop now action are the mitigations. The PRD gives org bundle creators the right to apply recipes, and this PR keeps that rule, so this trade-off needs product and security review before public preview.
2. **Built-in publisher key (R9, external input).** `builtinPublisherKeyHex` is a placeholder that does not decode. The built-in publisher stays inactive and trusts nothing until the real 64-hex key replaces it (decision 75). The key must come from the Grafana Labs support team. Do not merge a real key from anywhere else. Scenario 8 step 11 waits for it.
3. **Configured instance publishers (decision 76).** `recipe_publishers` is read at startup and trusted in every scope. A bad entry is logged and skipped, so its key stays untrusted. Config-backed publishers cannot be removed through the API.
4. **Signature canonicalisation (decision 55).** Numbers must be integers, keys are sorted, and HTML escaping is off. Review the verification order against `contracts/recipe-format.md`.
5. **Recipe share link has no URL (decision 81, departs from US6 wording).** The `share` step creates the link and stores only its hash. The token is never stored or shown. The card says "Shared" and points to the bundle's share panel. The recipe's own link counts toward the 3-link cap until it expires. Reviewers should confirm this product decision, or drop `share` for recipes.
6. **Known edge: duplicate bundle after a crash (decision 61).** If a replica crashes between creating a recipe's bundle and setting `bundle_uid`, the bundle can be created again after the 5-minute lease expires. No write is lost, and the duplicate is visible in the bundle list. This is accepted and not fixed in this PR.

---

## PR C (frontend): types, org page, share page, viewer and cURL export

**Branch**: `support-center-pr-c` (proposed). **Base**: `main`. **Depends on**: PR A's API.

**Tasks**: T004, T005, T025, T026, T032 to T036, T040, T049 to T053, T063, T071, T079, T080, T082 to T087, T120.

### Summary

- Types (`public/app/types/supportBundles.ts`, `accessControl.ts`), and `config.supportCenterEnabled` in `@grafana/data` and `@grafana/runtime` (decision 14).
- Org Support pages at `/support` and `/support/create` (nav entry "Support" under Help, decision 15).
- Bundle list with share status, create form with collectors, extra endpoints (max 10, http or https) and data sources (decisions 37, 52).
- Share links panel, and the public share page at `/support-bundles/share/:token` (no-store, no-referrer on the server route; the client route is listed before the instance route, decision 25).
- Bundle viewer: JSON and logs as text, connectivity recordings as request list plus detail, summary table, Copy as cURL (decisions 49, 50).

### Test evidence (run on this branch)

- `pnpm exec jest --no-watch` on `public/app/features/support-bundles`, `public/app/routes` and `public/app/core/navtree`: 18 suites, 262 tests passed.
- `pnpm typecheck` passed. ESLint on the changed frontend and e2e files reports no errors.
- `make i18n-extract` updated `public/locales/en-US/grafana.json`.
- The e2e flows are written but not run: `e2e-playwright/various-suite/support-center.spec.ts` covers T036, T053 and T087. No browser stack is installed, so these stay open.

### Flagged risks for security review

1. **Recorded content is untrusted.** Recorded headers, bodies and log lines go into text nodes only, never HTML (decision 49). The cURL command shell-quotes every argument, and single quotes become `'\''` (decision 50). Reviewers should check the escaping in `viewer/curl.ts` and `viewer/RecordingView.tsx`.
2. **Share page is unauthenticated.** It uses `Cache-Control: no-store` and `Referrer-Policy: no-referrer`, and it shows only a generic "not available" message on failure (FR-031).
3. **Out-of-process plugin capture (research R6).** The viewer shows "Grafana-side only" for recordings marked `grafana-side` (FR-020). The same product decision as PR A applies.
4. **Org bundles contain instance content and private-address endpoints (spec Assumptions).** The UI does not hide either. Flagged for security review, as in PR A.
5. **Permissions in the UI are a convenience only.** The server enforces each action, and the instance pages add the `ServerAdmin` role check (decision 29).

---

## PR D (frontend): recipes page, publishers page and the server admin rename

**Branch**: `support-center-pr-d` (proposed). **Base**: `main`. **Depends on**: PR B's API.

**Tasks**: T055, T058, T059, T102 to T106, T109, T113, T114.

### Summary

- Recipes pages at `/support/recipes` (org) and `/support-bundles/recipes` (server admin), nav ids `org-support-recipes` and `support-recipes` (decision 71).
- Paste or upload, verify, then show the "Verified · <publisher name>" badge, plain-language steps and apply (`RecipesPage.tsx`).
- Applied recipes panel: countdown for each logging step, Stop now, "Bundle created", and the "Shared" card for recipes with a `share` step (decision 81).
- Publishers page at `/support/publishers` and `/support-bundles/publishers`. The built-in publisher has no remove action (decision 79). Each Recipes page links to the publishers page instead of embedding it (decision 79).
- Server admin page renamed "Server admin → Support" and gated by the `ServerAdmin` role (decisions 34, 59).

### Test evidence (run on this branch)

- Jest on the recipes, publishers, SupportBundles and routes tests passes (part of the 18 suites in PR C's list). The new "Shared" case is in `AppliedRecipesPanel.test.tsx`.
- `pnpm typecheck` and ESLint pass.
- `e2e-playwright/various-suite/support-center.spec.ts` (recipe scenario, T106) is written but not run. It calls the publisher API from PR B. Its comment about the US7 API is out of date and can go when T106 runs (decision 80).

### Flagged risks for security review

1. **Process-wide recipe logging (spec Assumptions).** The UI shows the countdown and Stop now, but it does not limit who can apply a recipe. That limit is the server's permission check. The same trade-off as PR B applies.
2. **Built-in publisher key (R9, external input).** The publishers page lists the built-in publisher as inactive until the real key ships. It is the same placeholder as PR B (decision 75).
3. **Signed content is shown, not trusted.** "Verified" appears only after the server verifies the signature. Recipe steps are shown as plain-language text.
4. **Permissions.** The server enforces every action. The UI hides actions as a convenience only. Org Admins and server admins hold the same action names (decision 29).
5. **Recipe share link (decision 81).** The UI says "Shared" and does not show a URL. Product must confirm this before public preview.

---

## Open items before merge

- T036, T053, T087 and T106 (e2e flows) are written but not run, because no browser stack is available.
- T120 (Playwright), T122 (quickstart scenarios 1 to 10) and T123 (enterprise team grant) are open. Reasons are in `tasks.md` decisions 90 to 91.
- Product and security decisions: decision 81 (recipe share), research R6 (out-of-process capture), spec Assumptions (process-wide recipe logging, org bundles with instance content, private-address endpoints).
- Real built-in publisher key from the Grafana Labs support team (R9).
