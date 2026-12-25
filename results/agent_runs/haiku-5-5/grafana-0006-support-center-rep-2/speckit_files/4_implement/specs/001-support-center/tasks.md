# Tasks: Support Center

**Input**: Design documents from `/specs/001-support-center/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md does not ask for TDD, but plan.md's Testing section, AGENTS.md ("Write tests for new functionality") and quickstart.md's automated checks all require them. Within each story, test tasks come before the implementation they cover.

**Organization**: Tasks are grouped by user story. Phases run in priority order: P1 (US1, US2, US8), then P2 (US4, US5, US3), then P3 (US6, US7). Story labels keep the spec.md numbers, so `[US3]` is still the bundle viewer even though its phase comes after US5.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1 to US8, from spec.md. Setup, Foundational and Polish tasks have no story label.
- Every task names its exact file path(s). Directories under `specs/` are Spec Kit documents.
- Constrained fields cite `data-model.md` as `Entity.field`, for example `Support share link.token_hash`.

## Path Conventions

- Backend: `pkg/services/supportbundles/supportbundlesimpl/`, `pkg/infra/log/`, `pkg/services/sqlstore/migrations/`, `pkg/setting/`, `pkg/services/featuremgmt/`, `pkg/api/dtos/`
- Frontend: `public/app/features/support-bundles/`, `public/app/types/`, `public/app/routes/`, `public/app/core/navtree/sections/`
- E2E: `e2e/support-center.spec.ts`

## Decisions recorded by this step

These were decided without asking, because nobody was available to answer:

1. **Tests are included** (see the Tests note above).
2. **Server log collector and ring buffer are in Foundational (T018 to T020).** FR-004 requires `server-log` in every org bundle, so US1 cannot run without them.
3. **Connectivity collector belongs to US4 (T070).** US1's "default collectors" test therefore runs with `basic` and `server-log` until T070 lands. The org page offers `connectivity` only once it is registered. This avoids a stub.
4. **Collector scope for existing collectors (T021):** `basic` is `organization` (FR-004 needs it in org bundles). `settings`, `db` and `plugins` are `instance`. The PRD (section 7.3) is not in this repository, so this is a judgment call and is recorded in research.md R-scope when T021 runs.
5. **Org bundle body gains `dataSourceUids` (T064).** Spec US4 scenario 2 needs a way to select a subset of data sources, and contracts/http-api.md defines only `collectors` and `extraEndpoints`. The optional field is added to that contract.
6. **Instance publishers from server config (T110)** use a new key `recipe_publishers` under `[support_bundles]`. The plan does not name one, and FR-037 requires config-based instance publishers.
7. **Recipe re-apply while active returns 409** (data-model.md, Applied recipe validation). contracts/http-api.md E does not list this case, so the 409 is used.
8. **Verify tasks (T007 to T012)** write their outcome into the matching research.md R-item. If a check fails, the fallback that research.md names is used.
9. **Built-in publisher (T111)** ships a clearly marked placeholder key and fails closed. The real key must come from the Grafana Labs support team (research R9, external input).
10. **Replica identity (T075)** is `hostname:pid`, generated once per process and shared with the reconciler (T098).
11. **Org archives add `manifest.json` only for organization bundles (US1, T030).** The existing `TestService_bundleCreate` asserts the exact instance file list, and SC-008 keeps instance output unchanged. `basic.json` gains `scope` and `orgId` only in organization bundles (`omitempty`). Instance archives are unchanged. `manifest.json` lists the collectors that ran successfully, sorted.
12. **Org download or delete of a bundle that is not ready returns 409** (`contracts/http-api.md` E does not list it). Any lookup failure, including another org's bundle, returns 404 (research R3).
13. **Org collector runs isolate panics per collector** (spec edge case "keep the output of collectors that succeeded"). This also applies to instance bundles, so one panicking collector no longer fails the whole instance bundle.
14. **Frontend gate is `config.supportCenterEnabled`**, not `config.featureToggles.supportCenter`. The `@grafana/no-config-feature-toggles` lint rule forbids the legacy path. The flag is the one T003 sends from the backend. The field is added to `@grafana/data` and `@grafana/runtime` config.
15. **Org Support pages live at `/support` and `/support/create`** (nav entry "Support" under Help, navId `org-support-bundles`). The instance page stays at `/support-bundles`.
16. **Share status column reads an optional `shareLinks` summary.** The API does not return it until T043 and T052, so every org row shows "Not shared" until then.
17. **The org e2e spec lives at `e2e-playwright/various-suite/support-center.spec.ts`**, not `e2e/support-center.spec.ts`, because the repository keeps Playwright specs under `e2e-playwright/`. It is written but not run (T036 stays unchecked, no browser stack in this environment).
18. **Org routes check the org in two places**: the store lookup filters by `orgId` and `scope`, and the handler also uses the request-context org. An `Editor` or `Viewer` gets 403 from RBAC before the handler runs (T023 tests this). Instance routes are unchanged in this phase. Until Phase 5 (T056, T059), `GET /api/support-bundles` still lists every bundle, including org bundles. The toggle must stay off until then (research R-scope-2). Phase 5 resolved this (decision 29).
19. **Share routes refuse with 409** (`contracts/http-api.md` E does not list them): an unfinished bundle, an encrypted bundle, and a fourth active link all return 409 with an explanation. A label over 128 characters returns 400.
20. **Instance share routes accept instance-scoped bundles only.** An org bundle read through `/api/support-bundles/:uid/share-links` is 404. This narrows the instance family without changing its existing routes. The server-admin check stays in T056 and T059, and the known risk in research R-scope-2 still applies until then: org admins hold the same action names, so they can reach these routes.
21. **Active link cap (FR-025) is enforced by one transaction plus a process-level mutex.** Across replicas the cap is best effort. research.md R1 records the limit. A reviewer should confirm this before the toggle goes on for HA installs.
22. **Share link timestamps are RFC 3339 strings** (`createdAt`, `expiresAt`, `revokedAt`, `lastDownloadedAt`). `SupportShareLink` in `public/app/types/supportBundles.ts` already expects that form. Bundle timestamps stay Unix seconds.
23. **Public files route (T046) is implemented in `api_public.go`.** T081 still adds the instance and org file routes. Files are served as `text/plain`, so recorded content cannot run as a page. Only the archive download counts as a share download (FR-052).
24. **Org bundle list carries `shareLinks`, the active links only** (at most 3). It is one query per request, and revoked or expired links are left out. The instance list is unchanged (SC-008).
25. **The share page has a server route and a client route.** The server route `/support-bundles/share/:token` (`api.go`) sets `Cache-Control: no-store` and `Referrer-Policy: no-referrer` on the HTML. The client route is listed before the instance `/support-bundles` route in `getAppRoutes`, because the Switch matches by prefix and the instance page would otherwise render. `routes.test.tsx` covers that order.
26. **Revoke-before-delete.** Deleting a bundle (instance or org) revokes its links first, then removes the record (`removeBundleRecord`). A failed delete therefore never leaves a usable link.
27. **Database-backed tests use `TestIntegration*` names,** `SkipIntegrationTestInShortMode`, and a package `TestMain` (style guide). The pure token, hash and expiry tests run in the normal suite.
28. **The e2e flow (T053) is written but not run,** because no browser stack is available here. T053 stays unchecked.
29. **Server-admin guard on the instance family (T056, T059).** With the toggle on, every instance route (the `/api/support-bundles` group and the `/support-bundles` and `/support-bundles/create` pages) also requires `middleware.ReqGrafanaAdmin`, in addition to the action check. Org roles hold the same action names, so an org admin is refused with 403 (`TestInstanceAPI_OrgAdminIsForbiddenOnEveryInstanceRoute`). The guard is unconditional on `[support_bundles] server_admin_only`. With `server_admin_only = false`, org admins still hold the instance actions but are refused by this guard while the toggle is on. A reviewer should confirm this narrowing before the toggle goes on.
30. **Toggle-off path unchanged (FR-047).** The guard (decision 29) and the frontend `roles: ['ServerAdmin']` guard are added only with the toggle on. The nav title stays "Support bundles" with the toggle off.
31. **Instance download and delete refuse organization bundles.** `GET /api/support-bundles/:uid` on an org bundle redirects, as it does for an unknown UID. `DELETE` returns 404. The instance list reads instance-scoped bundles only (`store.ListInstance`). Cleanup still reads every bundle (`store.List`).
32. **Instance create records scope.** The POST response has `scope: "instance"` and no `orgId`. The job carries `ScopeInstance` and runs every requested collector of either scope, plus the always-included ones (T057). Instance archives get no `manifest.json` (decision 11). `collectors` is not added to the instance response.
33. **Instance share panel reuses `ShareLinksPanel` with `scope="instance"`.** Its endpoints are in `public/app/features/support-bundles/instance/api.ts`, a separate RTK slice. Org rows keep the org endpoints.
34. **Server-admin page title** is "Server admin → Support" (`pageNav` on the page, and the nav entry, both only with the toggle on).
35. **Test fixtures do not follow redirects** (`api_test.go`), so a 302 from the instance routes is asserted as sent.
36. **Connectivity in instance bundles checks the requester's organization.** An instance bundle has no organization of its own, and the instance create body has no endpoint field. So an instance bundle that selects `connectivity` checks that organization's data sources and no extra endpoints.
37. **`dataSourceUids` has two meanings** (contracts/http-api.md section B). Absent means every data source in the organization. An empty list means none. The UI omits the field while every data source is selected, so the existing request body is unchanged.
38. **Connectivity timeouts.** An extra endpoint, redirects included, has 15 s (FR-011). A data source health check has 30 s (`dataSourceCheckTimeout`, a judgment call, since the spec gives no limit). The check runs on its own goroutine, so a plugin that ignores its context still ends at the limit. The plugin goroutine is then left to finish on its own.
39. **Connectivity coverage.** `full` for core plugins (`plugins.ClassCore`), which run in process through `coreplugin`. `grafana-side` for every other plugin, as research R6 says. The pass or fail result of a data source is the health check result, not the recorded exchanges.
40. **Extra endpoint result.** Pass means the final status after redirects is below 400. A status of 400 or above is a fail with reason `http-status`. A revisit of any URL in the chain, or an 11th redirect, is `redirect-limit`. Each hop is one recorded exchange, and its `redirectedFrom` names the previous hop.
41. **Outbound transport for extra endpoints** is `httpClientProvider.GetTransport()` from `pkg/infra/httpclient` (T067). The alert notifier in this tree builds its Alertmanager client from `pkg/util/httpclient`, not from this provider. A reviewer should confirm that the proxy and TLS options match before the toggle goes on (FR-012).
42. **One collector, several archive files.** `SupportItem` gained `Extra []SupportItem`, so the connectivity collector writes `connectivity-summary.json` and the per-target recordings in one run. This is additive to the public interface.
43. **Concurrency** of 4 is one semaphore shared by data source checks and extra endpoint checks, so the two never run more than 4 at once together.
44. **Redaction of recorded exchanges.** Request and response headers go through `RedactHeader`. The URL masks a password in user info and the value of any sensitive query parameter. Bodies and error text go through `RedactText`. Recorded bodies are cut at 64 KiB and keep whole UTF-8 characters. The recorded `resolvedAddress` (on exchanges and summary rows) and the summary `message` are additive fields, listed in contracts/bundle-archive.md.
45. **Data source selection** keeps the organization's order by UID. A requested UID that is not in the organization is a summary row with `result: fail` and `reason: not-found`, with no recording.
46. **Ring buffer caps (T076).** A stored line is at most 4 KiB, marker included, and a longer line is cut at a UTF-8 boundary and ends with `…[truncated]`. The byte cap is 1 MiB across stored lines, and the oldest lines go first. Both values are judgment calls, since the spec gives none. Non-UTF-8 bytes are replaced with U+FFFD per run of invalid bytes (`strings.ToValidUTF8`). An unfinished line keeps at most 4 KiB, so a line longer than that is no longer split into several lines.
47. **Replica identity (T075) is in every bundle's `basic.json`,** instance included, because FR-016 names the replica for every bundle. This adds one field to instance archives. The existing instance tests still pass, but a reviewer should confirm this against SC-008.
48. **File routes (T081) on the instance and org families** list and read files through the same lookup as download. Encrypted bundles return 409 with an explanation. Unfinished bundles return 409. An unsafe path returns 400, and a file missing from the archive returns 404. Files are served as `text/plain` with `nosniff`. The archive is read as a stream on each request and no file is written to disk. The archive bytes themselves stay in the KV store, as before.
49. **Viewer data flow (T082 to T086).** `viewer/BundleViewer.tsx` is presentational and takes `readFile`. `viewer/BundleFiles.tsx` connects it to the org and instance RTK endpoints. The share page passes its own public endpoint. The viewer picks the view by file name and schema: a `connectivity/*.json` recording, the connectivity summary, or text. JSON is indented when it parses. Recorded text only ever goes into text nodes.
50. **cURL (T085) uses the recorded headers as they are.** The server already masked them (decision 44), so the command shows the same mask. It shell-quotes every argument, and single quotes become `'\''`.
51. **Share page (T050, T086).** The viewer replaces the static file table, so the table's test id is now `bundle-file-list`. The encrypted notice and the download link move into the viewer.
52. **Org and instance pages open the viewer in a drawer** from a View action on complete bundles. The instance action is shown only with `supportCenterEnabled`.
53. **T087 flow is written but not run.** It is in `e2e-playwright/various-suite/support-center.spec.ts` and uses an extra endpoint that points at the server's own `/api/health`. T087 stays unchecked because no browser stack is available here (same as decision 28).
54. **Recipe envelope and payload are strict.** Unknown fields are refused at the envelope, the payload and each step, not only at the envelope's top level. A step type's fields are listed in `recipe_steps.go`, so a field from another step type is refused too. Future format fields need a format version, not a silent pass.
55. **Canonical bytes and signature (T094, research R8).** The stdlib path is used: numbers are kept as literals and must be integers, the encoder sorts keys with HTML escaping off, and the signature is Ed25519 over those bytes. Verification runs in the contract's order (publisher, key ID, signature, expiry, then step limits). The key ID is checked against the publisher's stored key, so a record whose key ID does not derive from its key is refused as "does not match".
56. **Recipe refusal wording.** Messages follow the intent column of `contracts/recipe-format.md`. The signature message is "The recipe signature does not verify: it was altered or signed with a different key." (it includes "signature does not verify", as T088 requires).
57. **Logger override semantics (T096, research R5).** A replica's override set is replaced as a whole on each reconciler tick, so a logger missing from the set reverts. When several overrides hit one logger, the most recently applied live one wins. An override replaces the configured level in every handler, not only one. The check sits before each handler's configured filter, and the ring buffer handler gets the same check.
58. **Restart rule uses the replica's start time truncated to whole seconds.** A database that stores whole seconds still counts an override applied in the same second after start (FR-040).
59. **One bundle step per recipe, and endpoint or collector steps need one.** Extra endpoints and collectors feed the recipe's bundle, so a recipe with those steps but no bundle step is refused. A bundle step's delay is 0 to `recipe_max_duration` minutes (a judgment call; the spec gives no bound).
60. **Share step refused when bundles are encrypted.** The check is on the server's encryption configuration, because the bundle is not created until the step is due.
61. **Due bundle steps use a lease, then a bundle_uid.** A replica claims the step (lease 5 minutes), creates the bundle record, then sets `bundle_uid` once. A crash between those two writes can leave a duplicate bundle after the lease expires. This is accepted, since no write is lost and the duplicate is visible in the list.
62. **Lost bundles fail the recipe.** A bundle that ends in `error` or `timeout` fails the recipe with a reason. A bundle still pending after `bundleCreationTimeout` plus one minute fails the recipe with "did not finish in time". Both are the edge case "never dropped silently".
63. **Recipe completion.** A recipe is `completed` once its bundle step (if any) has a bundle and none of its logging overrides still runs. A stopped or failed recipe does not complete. Re-applying the same `recipe_id` in the same scope is refused (409) only while it is `active` (decision 7).
64. **Stop now also cancels a pending bundle step.** Only `active` recipes are claimed, so a stopped recipe's bundle never runs.
65. **Recipe bundle connectivity (T099).** An organization recipe runs its bundle as a service identity in the recipe's org, so data source checks read that org. An instance recipe has no organization, so it runs extra endpoints but no data source checks, which matches decision 36.
66. **Recipe share link: token not deliverable (resolved by decision 81).** The reconciler creates the link when the recipe's bundle completes. Nobody is there to receive the token, and the store keeps only its hash (FR-024). So the status card lists the link (label, expiry, counts) but no URL. Flagged in the T124 PR notes.
67. **Expired share links are removed by the reconciler.** Rows with `expires_at <= now` are deleted each tick (T098 step c). An expired link is already unusable. Only the list changes.
68. **Applied recipe JSON uses the names in the contract types.** `loggingOverrides`, `publisherKeyId`, `publisherType` and `scope` match `SupportAppliedRecipe`. The type gained an optional `shareLinks` summary. The list holds up to 100 recipes, newest first.
69. **`support_recipe_applied.failure_reason` (nullable, 255) is added** to the T013 migration. `data-model.md` section 6 names no reason column, and the spec requires one (edge case: bundle step fails).
70. **Built-in publisher is not yet trusted in verification.** `publishers_builtin.go` (T111) is US7. Until then `trustedPublishers` returns only instance and org publishers, so the built-in scope in FR-038 is not yet checked. (Superseded by decision 75: the built-in publisher now joins `trustedPublishers` once its key is active.)
71. **Recipe routes and pages.** The org family is `/api/org/support-recipes` and the instance family `/api/support-recipes` (server admins, `instanceGuard`). Pages are `/support/recipes` and `/support-bundles/recipes`, nav ids `org-support-recipes` and `support-recipes`. The server admin page is gated by the `ServerAdmin` role, as the instance page is.
72. **T106 is not run.** The e2e recipe test is in `e2e-playwright/various-suite/support-center.spec.ts`. It needs a browser stack, and it calls the publisher API from T112 (US7), which does not exist yet. Scenario 8 step 11 stays with T111. Step 2's "logger reads debug" is checked through the countdown, since no level API exists. T106 stays unchecked.
73. **Publisher create body (for T112).** The e2e test posts `{ displayName, publicKey }`, where `publicKey` is 64 hex characters. T112 should accept that shape, or the test changes with it.
74. **Publisher body and key rules (T112).** Both families take `{ displayName, publicKey }`. The key must be exactly 64 hex characters (32 bytes), and the key ID is derived on the server. A wrong key is a 400 that names the 32-byte rule. The contract is updated in contracts/http-api.md section D, and data-model.md stores the key as hex only.
75. **Built-in publisher placeholder (T111).** `builtinPublisherKeyHex` is a marked placeholder that does not decode, so the built-in publisher fails closed and trusts nothing until the real 64-hex key replaces it. It is listed on both pages with `active: false` and `removable: false`. Once active it is trusted in both scopes (`fixedPublishers`). Its type is `built_in`, the label the metrics and frontend types already use, not `builtin`.
76. **Configured instance publishers (T110).** `[support_bundles] recipe_publishers` is a comma-separated list of `display name=<64 hex>` entries. The name is everything before the last `=`. Names cannot contain commas, because the setting is split on commas. The entries are read at startup and are not stored in SQL. They are trusted in every scope and listed read-only (UID `config-<keyID>`). A bad entry is logged and skipped, so its key stays untrusted. This is a judgment call against failing startup. Config-backed publishers cannot be removed through the API (409 on the instance family).
77. **Publisher lists show what each scope trusts.** The organization list holds the built-in publisher, the configured instance publishers (read-only) and that org's stored publishers. The instance list holds the built-in publisher, the configured ones and the instance stored ones.
78. **Publisher removal refusals.** The built-in publisher returns 409 on both families. A configured publisher returns 409 on the instance family. A UID that is missing or belongs to another scope or org returns 404. Removal deletes the row, so recipes it signed are refused from then on (US7 scenario 3).
79. **Publishers page location (T113, T114).** The page is `PublishersPage`, routed at `/support/publishers` (org) and `/support-bundles/publishers` (server admin, ServerAdmin role). Nav entries are "Support publishers" and "Server admin → Publishers". T113 asked for the page to be mounted on the Recipes pages. It is not embedded, so it does not render twice. Each Recipes page has a "Manage publishers" link instead. A reviewer may prefer embedding.
80. **Publisher pages are not run in a browser.** The jest tests (PublishersPage.test.tsx) pass. The e2e test calls the publisher API, but T106 stays unchecked (decision 72), so it has not been run. Its comment about the US7 publisher API is out of date and can be dropped when T106 runs.
81. **Recipe share step: product decision (Phase 11, departs from US6 scenario wording).** The `share` step still creates the share link when the bundle completes. The token is not stored and not shown anywhere, and the public share endpoints are unchanged. The applied recipe card shows "Shared" and tells the admin to copy a link from the bundle's share panel, which creates a new link with its own token. The recipe's own link therefore cannot be opened from the card, and it counts toward the 3-active-link cap (FR-025) until it expires. US6 scenario wording expects the applier to receive a link, so a reviewer should confirm this before public preview. The alternative is to drop `share` from recipes.
82. **Usage stats (T115, FR-050).** Registered through `usageStats.RegisterMetricsFunc` in `getUsageStats`, and only with the toggle on. The values are the process counters from `metrics.go`, so they reset on restart: `stats.support_bundles.created.<scope>`, `stats.support_bundles.collectors_selected.<uid>` (built-in UIDs only, `-` replaced by `_`), `stats.support_share_links.created`, `stats.support_share_links.downloads` and `stats.support_recipes.applied.<publisher_type>`. A test reads them back from the counters.
83. **Collector selection is counted where bundles run (T115).** `bundle()` counts each selected built-in collector once per bundle, for instance, organization and recipe bundles alike. A nil `metrics` (some tests build a Service without it) records nothing.
84. **Toggle-off regression (T118).** `service_test.go` runs `ProvideService` with the toggle off and on. Off: no Support Center route answers (404 on eight paths) and no `grafana_support_*` series or `stats.support_*` usage keys exist. On: the same paths answer. The "on" check treats a connection error as a match, because a bare request can make a registered handler fail.
85. **Metrics review (T116).** The names, label sets and registration in `metrics.go` match `research.md` R12 and `contribute/backend/instrumentation.md`. Labels are `scope`, `collector` (6 built-in UIDs), and `publisher_type` (3 values). No org, user, UID or link label is used. Registration uses the injected registerer only with the toggle on, and `newMetrics` runs once per `ProvideService`, so `promauto` cannot see a duplicate.
86. **Generated code (T119).** `make gen-feature-toggles` reported the files up to date. `make gen-go` changed only the two `ProvideService` calls in `pkg/server/bootstrap/wire/wire_gen.go`. `make swagger-gen` is not needed, because no Support Center route is in `public/api-merged.json`.
87. **SQL matrix (T117).** `make devenv sources=postgres_tests,mysql_tests` started both databases in Docker. The `TestIntegration*` tests in `supportbundlesimpl` and in `sqlstore/migrations` passed on Postgres, MySQL and SQLite (SQLite skips `TestIntegrationMigrationLock`, as before). This is the feature's packages only. The full sharded repository run (`make test-go-integration-postgres`) was not run, because it covers the whole repository.
88. **Lint (T121).** `golangci-lint` was not installed, so it was installed with `go install` into `~/go/bin`. `make lint-go GO_LINT_FILES=...` on the touched packages reports 0 issues. Fixes in tests: response bodies are closed with checked `defer` closures, `InitTestDB` became `NewTestStore`, and `errors.Is` replaces `==`. The two deprecated-API calls carry `//nolint:staticcheck` with the same reason as the existing code.
89. **T120 partly run.** Jest passed (18 suites, 262 tests, including the new "Shared" case in `AppliedRecipesPanel.test.tsx`). `pnpm typecheck` and `eslint` on the changed frontend and e2e files passed. `make i18n-extract` updated `public/locales/en-US/grafana.json`. The Playwright run needs a browser, and none is installed, so T120 stays open.
90. **T122 not run.** The quickstart scenarios need the UI in a browser, and none is installed here. Backend scenarios are covered by the Go tests above. T122 stays open.
91. **T123 not applicable in this checkout.** `pkg/extensions/ext.go` (the enterprise build hook in `ENTERPRISE_EXT_FILE`) is absent, so no enterprise code is here. Nothing was added to the OSS tree. T123 stays open.
92. **Known edge for the PR notes only (decision 61).** A crash between creating a recipe's bundle and setting `bundle_uid` can leave a duplicate bundle after the lease expires. It is listed in PR B's notes and is not fixed here.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, configuration, shared types and access-control names that every story uses.

- [X] T001 Register the `supportCenter` feature toggle at public preview, default off, in `pkg/services/featuremgmt/registry.go` (confirm the owner field first, research R15), then run `make gen-feature-toggles`
- [X] T002 [P] Add `[support_bundles]` settings in `pkg/setting/setting_support_bundles.go`: `log_excerpt_lines` (2000), `share_link_ttl` (168h), `recipe_max_duration` (1440m), `extra_endpoint_max` (10); add matching defaults to `conf/defaults.ini` under `[support_bundles]`. `share_link_ttl` sets the initial `Support share link.expires_at`; `recipe_max_duration` is the upper bound for `Recipe step.durationMinutes` (see `data-model.md`).
- [X] T003 [P] Add a `supportCenterEnabled` flag to `pkg/api/dtos/frontend_settings.go`, set from the toggle in T001
- [X] T004 [P] Add `ActionSupportBundlesShare` (`support.bundles:share`) and `ActionSupportPublishersManage` (`support.publishers:manage`) to `public/app/types/accessControl.ts`, matching the Go names in T015
- [X] T005 [P] Add frontend types to `public/app/types/supportBundles.ts` for bundle scope, share link list item, recipe verify response, applied recipe, connectivity recording and connectivity summary, following `contracts/http-api.md` section D and `contracts/bundle-archive.md`
- [X] T006 Read `contribute/backend/instrumentation.md`, confirm or correct the metric names and label sets in research.md R12, and record the outcome there

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Verify the assumptions about existing Grafana code, then build the shared pieces that US1 needs and every other story reuses. **No user story work begins until this phase is complete.**

### Verification (record each outcome in the named research.md item; apply the fallback there if a check fails)

- [X] T007 Verify research R4 in `pkg/infra/log/log.go`: how handlers attach to the logger chain, and whether the level filter runs before fan-out. Record in research.md R4.
- [X] T008 Verify research R5 in `pkg/infra/log/log.go`: whether a per-logger level setter exists. If not, the fallback is a level registry (used by T094). Record in research.md R5.
- [X] T009 Verify research R6: the plugin health-check entry point, whether plugins receive an injected HTTP client, and how `pkg/infra/httpclient` middleware is added per call (locate the health-check path under `pkg/services/` and `pkg/plugins/`). Record in research.md R6.
- [X] T010 Verify research R7: the exact patterns `RedactedValue` applies, in `pkg/setting/setting.go`. Record in research.md R7.
- [X] T011 Verify research R8: `go.mod` has no canonical-JSON dependency. Record in research.md R8.
- [X] T012 Verify research R10: whether the background scheduler in `pkg/services/supportbundles/supportbundlesimpl/service.go` can run per-row due jobs. If not, the poll loop is used (T096). Record in research.md R10.

### Shared storage, interfaces and wiring

- [X] T013 Create `pkg/services/sqlstore/migrations/support_center_migration.go` with four tables and their indexes, and register it in the migration list: `support_bundle_share_link` (unique `token_hash`, index on `bundle_uid`), `support_recipe_publisher` (unique on `scope`, `org_id`, `key_id`), `support_recipe_applied`, `support_logging_override` (index on `applied_recipe_uid`). Columns follow `data-model.md`. Constrained fields: `Support share link.token_hash` (string(64), unique), `Support share link.label` (string(128), nullable), `Recipe publisher.key_id` (string(16)), `Recipe publisher.display_name` (string(128)), `Logging override.logger` (string(255)), `Logging override.level` (string(16)).
- [X] T014 [P] Extend `pkg/services/supportbundles/interface.go`: `Collector.Scope` (`organization` | `instance`), `Collector.IncludedByDefault` and `Collector.Default` flags, and `Bundle` fields `OrgID` (omitted for instance bundles), `Scope`, `Collectors`, `RecipeUID`, `Encrypted`, `Size`, `CreatorLogin`. Constrained fields: `Support bundle.orgId`, `Support bundle.scope`, `Support bundle.recipeUid`, `Support bundle.encrypted`, `Support bundle.size`, `Support bundle.creatorLogin`, `Support bundle.collectors`, and `Collector.scope` (`data-model.md`).
- [X] T015 [P] Add actions and fixed roles in `pkg/services/supportbundles/supportbundlesimpl/models.go`: `support.bundles:share` and `support.publishers:manage`, plus org-scoped fixed roles granted to the org Admin in its own org only (FR-044). Editor and Viewer get none. Keep the instance grant logic unchanged (FR-045). Check where fixed roles are defined in `pkg/services/accesscontrol/` before editing.
- [X] T016 Update `pkg/services/supportbundles/supportbundlesimpl/store.go`: the KV bundle record gains `orgId`, `scope`, `recipeUid`, `encrypted`, `creatorLogin` and `size`. A missing or 0 `Support bundle.orgId` reads as instance scope, so existing data needs no rewrite (FR-048). The list accepts an org filter and returns that org's bundles only, newest first. Add legacy-record cases to `store_test.go`.
- [X] T017 Add counters and a histogram in `pkg/services/supportbundles/supportbundlesimpl/metrics.go`, with names confirmed in T006: creation duration histogram labeled `scope`; bundles created by `scope`; collectors selected by bounded collector UID; share links created; share downloads; recipes applied by `publisher_type`. Do not use org, user, bundle UID or link label as labels.
- [X] T018 Add a bounded in-memory ring buffer log handler in `pkg/infra/log/ringbuffer.go` that keeps the last N formatted lines and their total bytes. Attach it in `pkg/infra/log/log.go` only when `supportCenter` is on (outcome of T007). Add `pkg/infra/log/ringbuffer_test.go` for ordering, capacity and concurrent writes.
- [X] T019 [P] Create `pkg/services/supportbundles/supportbundlesimpl/redact.go`: a fixed mask; a credential header deny-list (`Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key`, `X-Auth-Token`, and any header whose lower-cased name contains `token`, `secret`, `key` or `password`); a key/value pass for log lines and bodies (`password=`, `token:`, `"secret":` and similar); and a wrapper around `setting.RedactedValue` for settings. Add `redact_test.go` with a redaction test set covering SC-009.
- [X] T020 Create `pkg/services/supportbundles/supportbundlesimpl/collectors_server_log.go`, a collector that reads the ring buffer from T018, with `Scope` `organization` and `instance` and `IncludedByDefault` true. Register it only when the toggle is on.
- [X] T021 Set `Scope` on the existing collectors: `basic` is `organization`; `settings`, `db` and `plugins` are `instance` (decision 4). Record the decision in research.md under a new "R-scope" entry.
- [X] T022 Gate new behavior on `supportCenter` in `pkg/services/supportbundles/supportbundlesimpl/service.go`: register new collectors, routes and the reconciler tick only when the toggle is on, so the toggle-off path is unchanged (FR-047). Add the new dependencies (SQL store, HTTP client provider, settings) to `ProvideService`, then run `make gen-go`.

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Org admin creates a support bundle for their org (Priority: P1) 🎯 MVP

**Goal**: An org admin with no server admin rights creates, lists, downloads and deletes bundles for the current org from the org Support page.

**Independent Test**: Sign in as an org admin of a non-default org, open the org Support page, create a bundle with default collectors, confirm it completes and downloads, and confirm it is recorded with that org and org scope. Server admin rights are never used. (Until T070 lands, the default collectors are `basic` and `server-log`; see decision 3.)

### Tests for User Story 1

- [X] T023 [P] [US1] Add `pkg/services/supportbundles/supportbundlesimpl/api_org_test.go`: the org list returns only that org's bundles, newest first; a UID from another org returns 404; Editor and Viewer get 403 on every org bundle route (`contracts/http-api.md` section B)
- [X] T024 [P] [US1] Add `pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go`: an org bundle records its org ID and scope `organization`, filters requested collectors to organization scope, and always includes `basic` and `server-log` (`Support bundle.collectors`, FR-004)
- [X] T025 [P] [US1] Add `public/app/features/support-bundles/org/OrgSupportBundles.test.tsx`: the list shows state, creator, size, expiry and share status; create and delete controls follow the user's permissions
- [X] T026 [P] [US1] Add `public/app/features/support-bundles/org/OrgCreateBundle.test.tsx`: the collector picker offers only organization-scoped collectors, and `basic` and `server-log` are shown as always included and cannot be deselected

### Implementation for User Story 1

- [X] T027 [US1] Create `pkg/services/supportbundles/supportbundlesimpl/api_org.go` with routes under `/api/org/support-bundles`: GET list, POST create, GET `collectors` (organization-scoped only), GET `/:uid` (download) and DELETE `/:uid`. The org comes from the request context. Return 404 when `bundle.OrgID` differs. Use `support.bundles:read|create|delete`.
- [X] T028 [US1] In `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`, create org bundles: set org ID, scope `organization` and `creatorLogin`; filter requested collectors to organization scope; always add `basic` and `server-log`; move `Support bundle.state` through pending to complete or error. Keep the output of collectors that succeeded when another one fails (spec edge case).
- [X] T029 [US1] The org create response includes `scope` and `orgId` (FR-005). The request body is `{ "collectors": [uid...] }`, and `extraEndpoints` is handled in US4.
- [X] T030 [US1] Write `manifest.json` per `contracts/bundle-archive.md` (schema, uid, scope, orgId, collectors, recipeUid, redaction `v1`, createdAt). Add `scope` and `orgId` (org bundles only) to `basic.json` in the existing `basic` collector under `pkg/services/supportbundles/supportbundlesimpl/`. The `replica` field is added in T075.
- [X] T031 [US1] Emit one info log line per bundle create with bundle UID, org ID and login (FR-051). Observe the creation-duration histogram labeled `scope` in `metrics.go`.
- [X] T032 [US1] Add RTK Query endpoints in `public/app/features/support-bundles/org/api.ts` for org list, create, collectors and delete, plus the download URL.
- [X] T033 [US1] Create `public/app/features/support-bundles/org/OrgSupportBundles.tsx`: a table of state, creator, size, expiry and share status, newest first; a New bundle button; delete gated by permission.
- [X] T034 [US1] Create `public/app/features/support-bundles/org/OrgCreateBundle.tsx`: default collectors preselected; always-included collectors shown and locked; submit, poll until complete, then offer download.
- [X] T035 [US1] Add the org Support route in `public/app/routes/routes.tsx`, gated by `config.featureToggles.supportCenter`, and the navigation entry in `public/app/core/navtree/sections/help.navEntry.ts`.
- [ ] T036 [P] [US1] Add the org bundle flow to `e2e/support-center.spec.ts`: an org 2 admin creates a default bundle, sees it complete, downloads it, and an editor is denied (quickstart scenarios 1 and 2).

**Checkpoint**: User Story 1 works on its own. This is the MVP.

---

## Phase 4: User Story 2 - Admin shares a bundle with support without an account (Priority: P1)

**Goal**: An admin creates a share link for a finished, unencrypted bundle. Anyone holding the link can view the file list and download the archive without signing in. Revoking, deleting or expiry stops it.

**Independent Test**: Create a bundle and a share link, open the link in a signed-out session, confirm the file list and archive download work, then revoke the link and confirm it stops working.

### Tests for User Story 2

- [X] T037 [P] [US2] Add `pkg/services/supportbundles/supportbundlesimpl/share_test.go`: the token is 32 random bytes encoded as base64url without padding; the stored value is a 64-character SHA-256 hex digest; the token never appears in log output; expiry arithmetic uses `testing/synctest` (7 days by default; a download extends from the download time)
- [X] T038 [P] [US2] Add `pkg/services/supportbundles/supportbundlesimpl/store_share_test.go` with `TestIntegration*` names (SQL matrix): the 3-link cap refuses a 4th link under concurrent creates; revoke takes effect at once; deleting a bundle revokes all its links; lookup is by `token_hash` only
- [X] T039 [P] [US2] Add `pkg/services/supportbundles/supportbundlesimpl/api_public_test.go`: revoked, expired, unknown and deleted links return the same generic "not available" body (FR-031); required headers are present; a download increments the count, sets last download and extends expiry; creating a link for an encrypted or unfinished bundle is refused; a bundle with an active link survives cleanup (FR-030, synctest)
- [X] T040 [P] [US2] Add `public/app/features/support-bundles/share/SharePage.test.tsx` and `public/app/features/support-bundles/org/ShareLinksPanel.test.tsx`: the link is shown once with copy; the list shows label, created, expiry, download count and last download; revoke works

### Implementation for User Story 2

- [X] T041 [US2] Create `pkg/services/supportbundles/supportbundlesimpl/share.go`: token generation (`crypto/rand`, 32 bytes, base64url, no padding), SHA-256 hex hashing, expiry set to now plus `share_link_ttl`, and expiry extension on download (research R2, FR-029)
- [X] T042 [US2] Create `pkg/services/supportbundles/supportbundlesimpl/store_share.go`. Create a link in one transaction that counts active links (`revoked_at IS NULL AND expires_at > now`) for the bundle and refuses a fourth with a conflict. Look up by token hash. Revoke one link. Revoke all links of a bundle. Increment `download_count`, set `last_downloaded_at`, and extend `expires_at`. Constrained fields: `Support share link.token_hash`, `bundle_uid`, `org_id`, `label`, `created_by`, `created_at`, `expires_at`, `revoked_at`, `download_count`, `last_downloaded_at`. The "at most 3 active links per `bundle_uid`" invariant is in `data-model.md` Support share link.
- [X] T043 [US2] Add share-link routes: instance POST/GET `/api/support-bundles/:uid/share-links` and DELETE `/api/support-bundles/:uid/share-links/:linkUid` in `pkg/services/supportbundles/supportbundlesimpl/api.go`; the org mirror in `api_org.go`. Refuse unfinished or encrypted bundles with an explanation (FR-021, FR-022). Return the token once, plus a URL built as `<appURL>/support-bundles/share/<token>`. The list never includes the token or its hash. Creating a fourth link returns 409 with an explanation (US2 scenario 2).
- [X] T044 [US2] Revoke all share links when a bundle is deleted, in the delete path of `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`, for both the instance and org routes (FR-028)
- [X] T045 [US2] In the existing `Service.cleanup` in `pkg/services/supportbundles/supportbundlesimpl/service.go`, skip any bundle that still has an active link, so it is kept until its last link expires or is revoked (FR-030, research R14). Cite `Support share link.expires_at` and `Support share link.revoked_at` for the active-link check.
- [X] T046 [US2] Create `pkg/services/supportbundles/supportbundlesimpl/api_public.go` with unauthenticated routes: GET `/api/public/support-bundles/share/:token`, GET `.../files/*path` and GET `.../archive`. Every failure returns the same generic "not available" response (FR-031). Set `Cache-Control: no-store`, `Referrer-Policy: no-referrer` and `X-Content-Type-Options: nosniff`. The archive download extends expiry, increments the count and last-download time, and counts the share download (FR-029, FR-052). For encrypted bundles, allow archive download only, with no file list or viewer (spec US2 scenario 6).
- [X] T047 [US2] Log one info line each for share create and revoke (bundle UID, org ID, login, link label) and for each share download (bundle UID, org ID, link label). The token is never logged (FR-032, FR-051).
- [X] T048 [US2] Increment the share-link-created counter and the share-download counter in `pkg/services/supportbundles/supportbundlesimpl/metrics.go` at the points in T043 and T046
- [X] T049 [P] [US2] Create `public/app/features/support-bundles/org/ShareLinksPanel.tsx`: create with optional label, show the link once with copy, list label, created, expiry, download count and last download, revoke. Hide create when three links are active.
- [X] T050 [P] [US2] Create `public/app/features/support-bundles/share/SharePage.tsx`: a signed-out page showing the file list, archive download and a generic "not available" message. The viewer is added in T084.
- [X] T051 [US2] Add the public route `/support-bundles/share/:token` in `public/app/routes/routes.tsx`, outside sign-in and gated by the toggle. Add share-link RTK Query endpoints to `public/app/features/support-bundles/org/api.ts`.
- [X] T052 [US2] Add a share-status column to `public/app/features/support-bundles/org/OrgSupportBundles.tsx`, opening `ShareLinksPanel` from each row
- [ ] T053 [US2] Add the signed-out share flow to `e2e/support-center.spec.ts`: open the link in a signed-out session, download the archive, revoke, then confirm the deleted-bundle case shows the generic message (quickstart scenario 6)

**Checkpoint**: User Story 2 works on its own.

---

## Phase 5: User Story 8 - Server admin keeps the instance-wide page (Priority: P1)

**Goal**: The existing instance-wide support page keeps its behavior, now named "Server admin → Support". Existing request formats and outputs are unchanged, plus the new server log excerpt.

**Independent Test**: As a server admin, create a bundle from the server admin page with every collector. Confirm it matches today's output plus `server-log.txt`, and that the existing test scenarios still pass unchanged.

### Tests for User Story 8

- [X] T054 [P] [US8] Run the existing `pkg/services/supportbundles/...` tests unchanged (SC-008). Add a case to `pkg/services/supportbundles/supportbundlesimpl/api_test.go`: the instance POST response has `scope: instance` and no `orgId`; a legacy bundle with no `orgId` lists as instance
- [X] T055 [P] [US8] Add `public/app/features/support-bundles/SupportBundles.test.tsx`: the page is titled "Server admin → Support"; it lists instance bundles and offers all collectors

### Implementation for User Story 8

- [X] T056 [US8] In `pkg/services/supportbundles/supportbundlesimpl/api.go`, keep the instance request and response format (FR-005) and list only instance-scoped bundles. The POST response adds `scope: "instance"` and omits `orgId`. GET `collectors` returns every collector. The server-admin-only grant stays unchanged (FR-045).
- [X] T057 [US8] In `service.go` and `service_bundle.go`, instance bundles include all instance and organization collectors, plus the always-included `basic` and `server-log`. They have scope `instance` and no `orgId`.
- [X] T058 [US8] In `public/app/features/support-bundles/SupportBundles.tsx`, rename the page to "Server admin → Support". Update the entry in `public/app/core/navtree/sections/help.navEntry.ts`. Keep `SupportBundlesCreate.tsx` behaving as today, with `server-log` shown as always included. Add `ShareLinksPanel` to instance rows, using the instance endpoints.
- [X] T059 [US8] Gate the server admin page so org admins with default settings cannot open it or create instance bundles, in `public/app/routes/routes.tsx` and the navtree entry (spec US8 scenario 2)

**Checkpoint**: The existing instance workflow is unchanged, and the server admin rename is in place.

---

## Phase 6: User Story 4 - Connectivity check from the Grafana server (Priority: P2)

**Goal**: Each bundle health-checks data sources from the server and records every outgoing HTTP exchange. Admins can add up to 10 extra URLs, each checked once, with redirects followed.

**Independent Test**: Configure a data source with a reachable host and one with an unreachable host, add one extra URL, create a bundle with the connectivity collector, and confirm the summary shows the right pass or fail for each and the recordings hold the exchanges.

### Tests for User Story 4

- [X] T060 [P] [US4] Add `pkg/services/supportbundles/supportbundlesimpl/connectivity_transport_test.go` using `httptest`: the recorded request matches what was sent, including authentication the data source applied; `Authorization` is masked; the response body is capped at the first 64 KiB with a truncation flag; binary bodies are recorded as `encoding: omitted` (FR-009, FR-018, `contracts/bundle-archive.md`)
- [X] T061 [P] [US4] Add `pkg/services/supportbundles/supportbundlesimpl/connectivity_test.go` with `testing/synctest`: an extra endpoint that does not answer within 15 s is recorded as `timeout` while the bundle completes (FR-011); a two-redirect chain is recorded with `redirectedFrom`; a self-redirect or more than 10 hops gives `redirect-limit`; a private or loopback address is still checked and its address recorded; a data source without a health check is `not-checkable`; a hanging data source check fails after its timeout; concurrency is capped at 4
- [X] T062 [P] [US4] Add `pkg/services/supportbundles/supportbundlesimpl/connectivity_validation_test.go`: more than 10 endpoints, or a non-http(s) URL, is refused with a clear message and nothing is created (US4 scenario 5)
- [X] T063 [P] [US4] Extend `public/app/features/support-bundles/org/OrgCreateBundle.test.tsx`: the extra endpoint list allows at most 10 entries and validates http(s) client-side; the server remains authoritative

### Implementation for User Story 4

- [X] T064 [US4] Add an optional `dataSourceUids` array to the org create body in `specs/001-support-center/contracts/http-api.md` section B (decision 5), and document it in the same section.
- [X] T065 [US4] Create `pkg/services/supportbundles/supportbundlesimpl/connectivity_transport.go`: a `http.RoundTripper` wrapper that records each exchange (method, full URL, start time, duration, request headers as sent, response status and headers, TLS chain, first 64 KiB of body as text, error reason). Redact through `redact.go` before storing. Binary bodies are recorded as `omitted`. Constrained fields: `Connectivity recording` (`data-model.md` section 9).
- [X] T066 [US4] Create `pkg/services/supportbundles/supportbundlesimpl/connectivity.go`, data source checks: for each selected or all org data sources, run the plugin health check through the recording transport with concurrency 4 and a per-check timeout. Data sources with no health check are `not-checkable`. A hang becomes a timeout failure. Write one recording per data source at `connectivity/ds-<uid>.json` with `coverage` `full` or `grafana-side` (research R6, outcome of T009).
- [X] T067 [US4] In `connectivity.go`, extra endpoint checks: request each once through `pkg/infra/httpclient` using the same transport options as alert notifications (FR-012). Follow redirects manually (`http.ErrUseLastResponse`), up to 10 hops. Use a 15 s per-endpoint timeout (FR-011) and concurrency 4. Record each hop with `redirectedFrom`. Write `connectivity/ep-<n>.json`, with `n` 1-based in request order.
- [X] T068 [US4] In `connectivity.go`, add `validateExtraEndpoints`: at most `extra_endpoint_max` (10) entries, each http or https. Use it on the org create path and in recipe steps (T095). Constrained fields: `Recipe step.url` (max 10 across the bundle, including the admin's own, per `data-model.md`).
- [X] T069 [US4] In `connectivity.go`, write `connectivity-summary.json` (schema `grafana.support.connectivity-summary/v1`), one row per target: `result` (`pass`, `fail`, `not-checkable`), final `statusCode` after redirects, `dnsResult`, `resolvedAddress`, `latencyMs`, `certExpiresAt` and `reason`. Constrained fields: `Connectivity summary` target, pass and reason (`data-model.md` section 9).
- [X] T070 [US4] Register the `connectivity` collector: scope `organization`, default on for org bundles, selectable by the admin (FR-008). Constrained fields: `Collector.scope`, `Collector.Default` (`data-model.md` section 8).
- [X] T071 [US4] Extend `public/app/features/support-bundles/org/OrgCreateBundle.tsx`: add and remove extra endpoints (max 10, http or https), and select data sources (all by default), sending `extraEndpoints` and `dataSourceUids`
- [X] T072 [US4] Pass the org create body's `dataSourceUids` and `extraEndpoints` through to the connectivity collector in `service_bundle.go`, and refuse invalid input with the messages from T068 before the bundle is created

**Checkpoint**: The connectivity check works end to end. US1's default collectors now include `connectivity`.

---

## Phase 7: User Story 5 - Server log excerpt is included in every bundle (Priority: P2)

**Goal**: Every bundle contains the most recent server log lines at the current level, capped by line count and total size, with secrets redacted and the replica named.

**Independent Test**: Generate known log lines, create a bundle, and confirm the excerpt holds the most recent lines up to the cap, in order, with secrets masked.

### Tests for User Story 5

- [X] T073 [P] [US5] Extend `pkg/infra/log/ringbuffer_test.go`: exactly the most recent N lines are returned, in order, at the configured level; total byte cap; a line over the per-line cap is truncated with `…[truncated]`; non-UTF-8 bytes become U+FFFD (`contracts/bundle-archive.md`)
- [X] T074 [P] [US5] Add `pkg/services/supportbundles/supportbundlesimpl/collectors_server_log_test.go`: when fewer lines than the limit exist, the bundle still completes; `password=` and `token:` values are masked; `basic.json` names the replica (FR-016)

### Implementation for User Story 5

- [X] T075 [US5] Add `replica` to `basic.json` in the existing `basic` collector: `hostname:pid`, generated once per process and shared with the reconciler (decision 10). Also add `scope` and `orgId` if T030 did not already.
- [X] T076 [US5] Add the line-count cap (`log_excerpt_lines`, default 2000), total-byte cap and per-line truncation marker in `pkg/infra/log/ringbuffer.go`, with non-UTF-8 replacement. Constrained fields: none. The cap values come from T002.
- [X] T077 [US5] In `collectors_server_log.go`, pass each line through the `redact.go` key/value pass (FR-018) and write `server-log.txt` as UTF-8 text, oldest first, most recent last.

**Checkpoint**: Every bundle includes a redacted, bounded server log excerpt.

---

## Phase 8: User Story 3 - Support reads the bundle in the browser (Priority: P2)

**Goal**: The bundle viewer shows JSON and logs as text, recordings as a request list with a detail pane, and the connectivity summary as a table. Any recorded request can be copied as a cURL command.

**Independent Test**: Open a bundle with a recording and a summary in the viewer, select a request, copy it as cURL, and confirm the command has the same method, URL and headers that Grafana recorded.

### Tests for User Story 3

- [X] T078 [P] [US3] Add `pkg/services/supportbundles/supportbundlesimpl/api_files_test.go`: file list and file endpoints for instance, org and public routes; encrypted bundles refused (FR-021); a `..` path is rejected; a file is read from the archive without decompressing the whole archive into memory
- [X] T079 [P] [US3] Add `public/app/features/support-bundles/viewer/curl.test.ts`: the command has the recorded method, URL and headers; single quotes are escaped for the shell; masked values stay masked
- [X] T080 [P] [US3] Add `public/app/features/support-bundles/viewer/BundleViewer.test.tsx`, `RecordingView.test.tsx` and `ConnectivitySummary.test.tsx`: JSON and logs render as text; the request list and detail pane show the fields; the summary table has all columns; the `grafana-side` notice appears; encrypted bundles show download only; recorded text is never rendered as HTML

### Implementation for User Story 3

- [X] T081 [US3] Add `GET .../files` and `GET .../files/*path` to `api.go`, `api_org.go` and `api_public.go`. Refuse encrypted bundles (FR-021). Reject path traversal. Read from the archive per request.
- [X] T082 [P] [US3] Create `public/app/features/support-bundles/viewer/BundleViewer.tsx`: a file tree, and a read-only text view for JSON and logs. Encrypted bundles show a download action only.
- [X] T083 [P] [US3] Create `public/app/features/support-bundles/viewer/RecordingView.tsx`: a request list (method, URL, status, timing), a detail pane (request and response headers, TLS certificate details, first 64 KB of body as plain text), a Copy as cURL button, and a visible notice when `coverage` is `grafana-side` (FR-019, FR-020)
- [X] T084 [P] [US3] Create `public/app/features/support-bundles/viewer/ConnectivitySummary.tsx`: a table with target, pass or fail, status code, DNS result, resolved address, latency, certificate expiry and reason. `not-checkable` is shown as not checkable.
- [X] T085 [P] [US3] Create `public/app/features/support-bundles/viewer/curl.ts`: build a shell-escaped cURL command from the recorded method, URL and request headers (after redaction, FR-020)
- [X] T086 [US3] Mount the viewer on `org/OrgSupportBundles.tsx`, `SupportBundles.tsx` and `share/SharePage.tsx`
- [ ] T087 [US3] Add the viewer and Copy as cURL flow to `e2e/support-center.spec.ts`: open a recording, copy as cURL, and check the method, URL and headers

**Checkpoint**: Support can read and replay the evidence in the browser.

---

## Phase 9: User Story 6 - Support sends a signed recipe for bounded debug logging (Priority: P3)

**Goal**: An admin pastes a signed recipe. Grafana verifies it, describes each step, and on apply sets the named loggers to debug for a bounded time. It can also add endpoints and collectors and create a delayed bundle, optionally with a share link. Stop now reverts immediately, and every replica follows.

**Independent Test**: Apply a recipe with a 5-minute debug log step, confirm the logger is at debug, then wait for the expiry (or use Stop now) and confirm the previous level is restored with no restart.

### Tests for User Story 6

- [X] T088 [P] [US6] Add `pkg/services/supportbundles/supportbundlesimpl/recipe_verify_test.go` using a key generated in the test: a valid envelope verifies; a tampered payload gives "signature does not verify"; an unknown `keyId` gives "not trusted in this scope"; a `keyId` mismatch is refused; a past `expiresAt` gives "expired on <date>"; unknown top-level fields and unknown step types are refused; floats, NaN and Infinity are refused; canonical bytes do not depend on key order or whitespace; HTML characters are not escaped (`contracts/recipe-format.md`)
- [X] T089 [P] [US6] Add `pkg/services/supportbundles/supportbundlesimpl/recipe_steps_test.go`: duration 1441 and 0 are refused with "Step N: duration must be between 1 and 1440 minutes"; a non-http(s) endpoint is refused; endpoints beyond 10, counting the admin's own, are refused; a collector outside the recipe's scope is refused; `share` is refused for encrypted bundles; one bad step refuses the whole recipe
- [X] T090 [P] [US6] Add `pkg/services/supportbundles/supportbundlesimpl/recipe_scope_test.go`: an org recipe is verified against built-in, instance and that org's publishers; an org N publisher does not verify org M or instance recipes; an instance publisher verifies org recipes; the same `keyId` in two scopes resolves to the correct publisher
- [X] T091 [P] [US6] Add `pkg/services/supportbundles/supportbundlesimpl/reconciler_test.go` with `testing/synctest`: an override reaches each replica within one 10 s tick; expiry reverts; Stop now reverts on the next tick; the restart rule ignores overrides applied before the replica started; one replica claims a due bundle step; a survivor re-claims after the lease expires; `bundle_uid` is set once
- [X] T092 [P] [US6] Add `pkg/services/supportbundles/supportbundlesimpl/store_recipe_test.go` with `TestIntegration*` names: re-applying the same `recipe_id` in the same scope while active is refused; Stop now sets state `stopped` and ends the overrides; publishers are unique on scope, org and key ID
- [X] T093 [P] [US6] Add `public/app/features/support-bundles/recipes/RecipesPage.test.tsx` and `AppliedRecipesPanel.test.tsx`: the badge reads "Verified · <publisher name>"; steps are shown in plain language; each logging step has a countdown; Stop now works

### Implementation for User Story 6

- [X] T094 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/recipe_verify.go`: parse the envelope; refuse unknown top-level fields and step types; canonicalise `payload` (sorted keys, no whitespace, no HTML escaping, integers only); select publishers by scope; check `keyId` as the first 16 hex characters of SHA-256 of the public key; verify the Ed25519 signature; check `expiresAt` against the server clock; use the refusal messages in `contracts/recipe-format.md`. Constrained fields: `Recipe.payload.expiresAt`, `Recipe.keyId`, `Recipe.signature`.
- [X] T095 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/recipe_steps.go`: validate each step against its limits, refusing the whole recipe on any violation; give plain-language descriptions (for example "Set logger X to debug for N minutes"). Constrained fields: `Recipe step.durationMinutes`, `Recipe step.level`, `Recipe step.logger`, `Recipe step.url`, `Recipe step.uid`, `Recipe step.share`, `Recipe step.delayMinutes`.
- [X] T096 [US6] Create `pkg/infra/log/logging_levels.go` (or extend `pkg/infra/log/log.go`, per outcome of T008): a per-logger level registry keyed by logger name, which the existing filter consults. It supports set, revert to the configured level, and restore on restart. Add `pkg/infra/log/logging_levels_test.go`.
- [X] T097 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/store_recipe.go`: publisher create, list and hard delete; applied recipe insert, list, and stop; logging override insert and end. Constrained fields: `Applied recipe.scope`, `org_id`, `publisher_type`, `state`, `steps_json`, `applied_at`, `bundle_due_at`, `bundle_claimed_by`, `bundle_claimed_until`, `bundle_uid`, `stopped_at`; `Logging override.logger`, `level`, `applied_at`, `ends_at`. The invariant that `ends_at - applied_at` is at most 1440 minutes is in `data-model.md` Logging override.
- [X] T098 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/reconciler.go`, run on a 10 s tick from `Service.Run` in `service.go`: (a) compute the desired level per logger from active overrides with `applied_at >= replica start` and `ends_at > now`, then set or revert through `logging_levels.go`; (b) claim due bundle steps with a conditional update (`bundle_claimed_by`, `bundle_claimed_until = now + 5 min`, only where unclaimed or expired and `bundle_uid` is null); (c) remove expired share links. Record the outcome of T012 in research.md R10.
- [X] T099 [US6] In `reconciler.go` and `service_bundle.go`, a due bundle step creates a bundle with the listed collectors plus the always-included ones, sets `bundle_uid` once, and adds a share link when `share` is set and the bundle is not encrypted. On failure, mark the applied recipe `failed` with a reason, so the step is never dropped silently (edge case).
- [X] T100 [US6] Create `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go`: instance routes under `/api/support-recipes` (POST verify, POST apply, GET applied, POST `/applied/:uid/stop`) and org routes under `/api/org/support-recipes`. Apply requires `support.bundles:create` and org scope from the request context. A second active apply of the same `recipe_id` in the same scope returns 409 (decision 7). Store applier, time, publisher, steps, state and any bundle created (FR-043).
- [X] T101 [US6] On apply, write logging overrides with `ends_at = now + durationMinutes`. Stop now sets `ends_at = now` and state `stopped` (FR-042). Count recipes applied by `publisher_type`. Emit one log line per apply (FR-051).
- [X] T102 [P] [US6] Create `public/app/features/support-bundles/recipes/recipes.api.ts` with RTK Query endpoints for verify, apply, applied list and stop
- [X] T103 [US6] Create `public/app/features/support-bundles/recipes/RecipesPage.tsx`: paste or upload, verify, show the badge and plain-language steps, then apply
- [X] T104 [US6] Create `public/app/features/support-bundles/recipes/AppliedRecipesPanel.tsx`: active recipes, a countdown for each logging step, and Stop now
- [X] T105 [US6] Add org and server admin Recipes routes in `public/app/routes/routes.tsx`, gated by the toggle, and navigation entries in `help.navEntry.ts`
- [ ] T106 [US6] Add the recipe scenario to `e2e/support-center.spec.ts`: quickstart scenario 8, steps 1 to 10 (step 11 waits for the built-in key, T111)

**Checkpoint**: Signed recipes verify, apply, revert and stop, and the replicas converge.

---

## Phase 10: User Story 7 - Org admins manage trusted publishers for their org (Priority: P3)

**Goal**: An org admin adds, lists and removes publishers for their org. Server admins add instance-wide publishers. The built-in Grafana Labs Support publisher is listed and cannot be removed.

**Independent Test**: Add a publisher in an org, paste a recipe it signed, confirm it verifies, remove the publisher, and confirm the same recipe is refused.

### Tests for User Story 7

- [X] T107 [P] [US7] Add `pkg/services/supportbundles/supportbundlesimpl/publishers_builtin_test.go`: the built-in publisher fails closed when its key is absent or not 32 bytes; it is listed and has no remove path (FR-036)
- [X] T108 [P] [US7] Add `pkg/services/supportbundles/supportbundlesimpl/api_publishers_test.go`: a malformed key is refused with a clear message (wrong length, not decodable); the key ID is derived on the server; a duplicate is refused with 409; an org A publisher is invisible to org B; after removal, its recipes are refused (US7 scenarios 2 to 4)
- [X] T109 [P] [US7] Add `public/app/features/support-bundles/publishers/PublishersPage.test.tsx`: the built-in publisher shows no remove action; add validates the display name and key; removal updates the list

### Implementation for User Story 7

- [X] T110 [US7] Add `recipe_publishers` to `pkg/setting/setting_support_bundles.go` and `conf/defaults.ini` (decision 6). Load it at startup as instance-scoped publishers, validated like API-added keys (FR-037).
- [X] T111 [US7] Create `pkg/services/supportbundles/supportbundlesimpl/publishers_builtin.go`: a constant Ed25519 placeholder key, clearly marked, that fails closed when absent or malformed, plus the built-in display name and a non-removable flag (FR-036, research R9). The real key is external input from the Grafana Labs support team. Until it arrives, the built-in publisher is inactive.
- [X] T112 [US7] Create `pkg/services/supportbundles/supportbundlesimpl/api_publishers.go`: GET, POST and DELETE at `/api/org/support-publishers[/:uid]` (org admins, own org only) and `/api/support-publishers[/:uid]` (server admins, instance scope). Validate that the public key decodes to exactly 32 bytes. Derive `key_id` on the server. Refuse removing the built-in one. Constrained fields: `Recipe publisher.public_key` (32 bytes), `key_id`, `display_name`, `org_id`, `scope`, `created_by`.
- [X] T113 [US7] Create `public/app/features/support-bundles/publishers/PublishersPage.tsx`: list with key ID and no remove action for the built-in publisher; add with display name and public key; remove. Mount it on the org Recipes page and the server admin Recipes page.
- [X] T114 [US7] Add publisher routes in `public/app/routes/routes.tsx` and navigation entries in `help.navEntry.ts`

**Checkpoint**: Publishers can be managed per org and per instance.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Usage stats, metrics review, SQL matrix, regression checks and PR preparation.

- [X] T115 [P] Register usage stats through `usageStats.RegisterMetricsFunc` in `pkg/services/supportbundles/supportbundlesimpl/metrics.go` for bundles per scope, collectors selected, share links created, share downloads and recipes applied per publisher type (FR-050)
- [X] T116 Review all metrics against `contribute/backend/instrumentation.md`: registration, duplicate registration, label cardinality and naming. No org, user, UID or link-label labels (AGENTS.md Code Review Rules).
- [X] T117 [P] Run the SQL matrix: `make devenv sources=postgres_tests,mysql_tests`, then `make test-go-integration-postgres` and the MySQL equivalent. Fix any migration or `TestIntegration*` failure found.
- [X] T118 Regression check for the toggle-off path: `go test ./pkg/services/supportbundles/...` must pass unchanged, and no new routes may be registered when the toggle is off (FR-047, SC-008)
- [X] T119 [P] Regenerate what changed: `make gen-feature-toggles`, `make gen-go`, and `make swagger-gen` if API annotations were added. Confirm the diff holds only the expected generated files.
- [ ] T120 [P] Frontend checks: `pnpm exec jest --no-watch public/app/features/support-bundles`, `pnpm typecheck`, `pnpm lint`, `pnpm e2e:playwright e2e/support-center.spec.ts`
- [X] T121 [P] Backend checks: `make lint-go`, and `go test` for each changed package, including `./pkg/infra/log/...`
- [ ] T122 Run quickstart.md scenarios 1 to 10 against a local instance. Record which pass, which are automated, and which need the built-in key (scenario 8 step 11).
- [ ] T123 Wire team-based bundle reading for org admins using the existing role picker (FR-046). This applies to enterprise builds only; the OSS build is unchanged.
- [X] T124 Prepare the PR descriptions for PRs A to D (see Implementation Strategy). Each description lists the flagged risks: out-of-process plugin capture (research R6), the built-in publisher key (R9), and the spec Assumptions flagged for security review (process-wide recipe logging, org bundles containing instance content, private-address endpoints). Do not push. AGENTS.md requires human approval before any `git push`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup. Blocks all user stories. Verification tasks T007 to T012 come first.
- **User stories (Phases 3 to 10)**: each depends on Foundational. Within the P1 group, US1 is the MVP. US2 and US8 extend the same org and instance route families, so run them after US1's routes exist.
- **Polish (Phase 11)**: depends on the stories it covers

### User Story Dependencies

- **US1 (P1)**: needs Foundational only. Its default collectors include `connectivity` once T070 lands (decision 3).
- **US2 (P1)**: needs US1 routes (T027, T043 extends them) and the share store (T042)
- **US8 (P1)**: needs Foundational. Shares the instance routes with US2 (T043), so do US8 after US2 or coordinate the file edits.
- **US4 (P2)**: needs US1 (org create path, T028). Its connectivity collector (T070) is needed by US1's default bundle.
- **US5 (P2)**: needs Foundational (T018 to T020). Its ring buffer caps refine that work.
- **US3 (P2)**: needs US1 (org routes), US2 (public share routes), and the recording format (US4 T065 to T069) to view recordings. The file-list endpoints (T081) can start earlier.
- **US6 (P3)**: needs Foundational (T013, T015, T022) and the org route family from US1. Bundle steps reuse US1's create path and US4's endpoint validation (T068).
- **US7 (P3)**: needs US6's publisher store (T097) and verify (T094)

### Within Each User Story

- Tests come first, and tests and implementation in different files can run in parallel
- Store before service, service before route, route before UI
- Story complete before moving to the next priority

---

## Parallel Example: User Story 1

```bash
# Tests for US1 (different files):
Task: "T023 api_org_test.go"
Task: "T024 service_bundle_test.go"
Task: "T025 OrgSupportBundles.test.tsx"
Task: "T026 OrgCreateBundle.test.tsx"
```

---

## Implementation Strategy

### Suggested PR split (plan.md, Phasing and PRs)

- **PR A (backend)**: toggle, migrations, org scope, share links, redaction, server log, connectivity, files API, metrics and the instance API. Tasks: T001 to T003, T006 to T024, T027 to T031, T037 to T048, T054, T056, T057, T060 to T070, T072 to T078, T081, T115 to T119, T121.
- **PR B (backend)**: recipes, publishers, logging overrides and the reconciler. Tasks: T088 to T101, T107 to T112. Depends on PR A's migrations.
- **PR C (frontend)**: types, org page, share page, viewer and cURL export. Tasks: T004, T005, T025, T026, T032 to T036, T040, T049 to T053, T063, T071, T079, T080, T082 to T087, T120. Depends on PR A's API.
- **PR D (frontend)**: recipes page, publishers page and the server admin rename. Tasks: T055, T058, T059, T102 to T106, T109, T113, T114. Depends on PR B's API.
- **Not yet assigned to a PR**: T122 (manual validation), T123 (enterprise team grant) and T124 (PR descriptions) are finishing steps.

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (blocks everything)
3. Phase 3: US1
4. Stop and validate US1 independently with quickstart scenarios 1 and 2

### Incremental Delivery

1. Setup and Foundational → foundation ready
2. US1 → test independently → MVP
3. US2 and US8 → share links, instance page unchanged
4. US4, US5, US3 → connectivity, server log, viewer
5. US6, US7 → recipes and publishers
6. Polish

---

## Notes

- `[P]` tasks touch different files and have no dependency on an unfinished task
- `[Story]` maps each task to its user story for traceability
- Each story is independently completable and testable, except where the Dependencies section names a dependency
- Verify tasks T007 to T012 record their outcome in research.md and must finish before the dependent task
- Avoid vague tasks and same-file conflicts across stories without coordination
- Push and PR creation need human approval (T124)

---

## Task count

- Total: 124 tasks
- Setup: 6 (T001 to T006)
- Foundational: 16 (T007 to T022), including 6 verification tasks
- US1: 14 (T023 to T036)
- US2: 17 (T037 to T053)
- US8: 6 (T054 to T059)
- US4: 13 (T060 to T072)
- US5: 5 (T073 to T077)
- US3: 10 (T078 to T087)
- US6: 19 (T088 to T106)
- US7: 8 (T107 to T114)
- Polish: 10 (T115 to T124)
