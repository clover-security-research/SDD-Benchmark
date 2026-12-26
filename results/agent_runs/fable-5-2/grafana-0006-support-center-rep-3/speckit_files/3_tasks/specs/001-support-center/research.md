# Phase 0 Research: Support Center

**Feature**: `001-support-center` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below was decided from the specification and from the code in this repository. Items that the product owner or Support Engineering should confirm are collected under [Decisions to confirm](#decisions-to-confirm) at the end.

## What exists today

Findings from the repository that the design builds on.

| Area | Finding | Where |
|------|---------|-------|
| Bundle service | One service registers routes, fixed roles and four collectors; bundles are built in a goroutine with a 20-minute timeout | `pkg/services/supportbundles/supportbundlesimpl/service.go`, `service_bundle.go` |
| Storage | Bundle record and tarball (base64 inside JSON) are one value in `kv_store`, namespace `supportbundle`, `org_id = 0`. Listing loads every tarball. `kv_store.value` is `LONGTEXT` on MySQL | `supportbundlesimpl/store.go`, `pkg/services/sqlstore/migrations/kv_store_mig.go` |
| Authorization | Three unscoped actions (`support.bundles:read`, `:create`, `:delete`) checked per route. No ownership check on download or delete. Roles are granted to Grafana Admin, plus org Admin when `server_admin_only = false` | `supportbundlesimpl/api.go`, `models.go` |
| Collectors | `basic` (always), `settings`, `db`, `plugins`, `usage-stats`, `folder-stats`, user stats, LDAP, `oauth-*`. `plugins` and `folder-stats` report across all orgs. A collector returns a single file | `supportbundlesimpl/collectors.go`, `pkg/services/folder/folderimpl/folder.go`, others |
| Redaction | Only inside the settings collector, through `setting.RedactedValue` | `pkg/setting/setting.go`, `pkg/setting/provider.go` |
| Page | Help → Support bundles at `/support-bundles`, Redux slice, two components | `public/app/features/support-bundles/`, `pkg/services/navtree/navtreeimpl/navtree.go` |
| Logging | `logManager` keeps named loggers and per-handler filters built once from configuration. No in-memory buffer and no way to change a level at run time. `pkg/infra/log` is its own Go module | `pkg/infra/log/log.go` |
| HTTP capture | `harcapture.Buffer` records data source HTTP exchanges verbatim, with no redaction and no body limit, for the on-demand diagnostics feature. It is installed only for `QueryData`, and only sees in-process (core) plugins | `pkg/infra/httpclient/harcapture/`, `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go` |
| Outbound rules | `[security] data_source_proxy_whitelist` and the `DataSourceRequestURLValidator` (no-op in OSS, request security in Enterprise) apply to data source requests and redirects | `pkg/services/validations/`, `pkg/infra/httpclient/httpclientprovider/host_redirect_validation_middleware.go` |
| Request log | "Request Completed" logs the request path and referer; the request logger carries `orgId` for signed-in requests | `pkg/middleware/loggermw/logger.go`, `pkg/services/contexthandler/contexthandler.go` |
| Org deletion | Deletes rows by `org_id` from a fixed table list that already includes `kv_store` | `pkg/services/org/orgimpl/store.go` |
| Feature toggles | New toggles must be named `component.flagName`; a test enforces it | `contribute/feature-toggles.md`, `pkg/services/featuremgmt/toggles_gen_test.go` |

## Decisions

### R1. Feature toggle name

- **Decision**: Register the toggle as `grafana.supportCenter` (owner `identityAccessTeam`, `RequiresRestart: true`, Go and React generation, expression `false`). Documentation calls it "the `supportCenter` toggle" and gives the full name.
- **Rationale**: The specification names the toggle `supportCenter`, but this repository rejects new un-prefixed names in `toggles_gen_test.go`. Roles and routes are registered at start-up, so the toggle needs a restart.
- **Alternatives considered**: Registering `supportCenter` as a legacy-style flag — rejected, the legacy targets exist only for flags that predate the convention.

### R2. Where bundles are stored

- **Decision**: Keep bundle records in `kv_store`. Instance-wide bundles stay in namespace `supportbundle` with `org_id = 0`, exactly where they are today. Org-scoped bundles use the same namespace with `org_id = <bundle org>`. The tarball of new bundles moves to a second namespace, `supportbundle.data`, under the same `org_id` and key; a record with an inline tarball (created before the upgrade) is still read.
- **Rationale**:
  - Bundles created before the upgrade are already instance-wide and org-less without any data migration (FR-010), and turning the toggle off again leaves one store, not two.
  - An org-scoped lookup only ever reads the caller's own `org_id` partition, so a wrong identifier cannot reach another org's bundle by construction (FR-005).
  - Org deletion already deletes `kv_store` rows by `org_id`.
  - Splitting the tarball out stops list requests from loading every archive, which matters once every org has bundles.
- **Alternatives considered**: A new `support_bundle` table with a blob column — cleaner to query, but needs a data migration from `kv_store`, leaves two stores while the toggle is off, and gives nothing the partitioned key-value layout does not. Object storage — a new external dependency, excluded by FR-044.

### R3. Where the new entities are stored

- **Decision**: Four new SQL tables, created by migrations in `pkg/services/sqlstore/migrations/supportcenter_mig.go`: `support_bundle_share`, `support_trusted_publisher`, `support_recipe_run`, `support_log_level_override`. Each has an `org_id` column (`0` for instance) and is added to the org deletion list. See [data-model.md](./data-model.md).
- **Rationale**: Share links are looked up by token fingerprint, recipe runs are claimed with conditional updates, and overrides are polled by every server; these need indexes and atomic updates that the key-value store does not offer. SQL is the only shared state every Grafana install already has (FR-044).
- **Alternatives considered**: Key-value store for everything — no unique index on the fingerprint, no atomic claim. App SDK resources under `apps/` — larger change than the feature needs, and the existing bundle service is a legacy service.

### R4. Representing "instance-level access" in RBAC

- **Decision**: Add one action, `support.bundles.instance:access`, in a new fixed role `fixed:support.bundles.instance:writer`. It is granted to Grafana Admin, and also to org Admin when `server_admin_only = false`. The existing reader and writer roles keep their names and are granted to org Admin and Grafana Admin when the toggle is on and `org_bundles_enabled = true`; otherwise grants are as today. New actions `support.bundles:share` (writer role), `support.publishers:read` (writer and publisher roles) and `support.publishers:write` (new role `fixed:support.publishers:writer`).
- **Rationale**: The specification gives the existing permissions to every org admin, so they can no longer mean "may see everything". Something has to separate instance access from org access, and it must be an RBAC permission so that `server_admin_only = false` and delegated custom roles keep working. Checking `IsGrafanaAdmin` directly would break both. FR-041 lists the roles that must exist; it does not forbid one more.
- **Consequence to document**: An Enterprise custom role that today holds only the three existing actions becomes org-level after the toggle is turned on. Its holders must be given the new instance role to keep instance-wide access. This fails closed.
- **Alternatives considered**: Scopes on the existing actions (`support.bundles:scope:instance`) — unscoped permissions already stored in custom roles would stop matching scoped evaluators, with the same upgrade effect but less visibly.

### R5. One access decision for every bundle operation

- **Decision**: A single function, `resolveAccess(requester) → {orgID, instance bool}`, and a single store entry point, `getForCaller(ctx, access, uid)`. Every handler that names a bundle (download, files, delete, links, revoke) goes through it. An org caller reads only its own partition; an instance caller reads partition `0` and then all partitions. Anything else is `ErrBundleNotFound`, mapped to the same response as a missing bundle.
- **Rationale**: FR-005 is the requirement most easily broken by a handler added later. Making the unchecked lookup unexported and the checked one the only way to obtain a bundle removes the opportunity. A table-driven test runs every route against two orgs and an instance bundle (SC-005).
- **Alternatives considered**: Per-handler checks — what exists today, and the reason the gap exists.

### R6. How the scope of a new bundle is decided

- **Decision**: The create request may carry `scope`. Omitted: instance-wide if the caller has instance access (today's scripts, FR-007), org-scoped otherwise. `"org"`: org-scoped for the caller's current org. `"instance"` without instance access: refused. For an org-scoped bundle, naming any collector whose scope is not `org`, or an unknown collector, is refused with 400 and no bundle is created. The same function is used by recipe bundle steps.
- **Rationale**: A server admin must be able to make an org-scoped bundle from the org page, so the request has to be able to ask. Asking is not deciding: the server validates the request against the caller's permissions (FR-004).

### R7. Collector scope and the collector interface

- **Decision**: Add `Scope` (`org` or `instance`) to `supportbundles.Collector`; the zero value means `instance`. Add an optional `ItemsFn` returning several files. The bundle's org, scope, requester and connectivity options are passed to collectors in the `context.Context` (`supportbundles.BundleContextFrom(ctx)`), so the existing `Fn` signature does not change.

  | Collector | Scope | Always included | Change |
  |-----------|-------|-----------------|--------|
  | `basic` | org | yes | adds the name of the server that built the bundle |
  | `server-log` (new) | org | yes | filtered in org-scoped bundles |
  | `connectivity` (new) | org | no, default on | — |
  | `plugins` | org | no | plugin settings limited to the bundle's org in org-scoped bundles |
  | `folder-stats` | org | no | folders of the bundle's org only in org-scoped bundles |
  | `settings`, `db`, `usage-stats`, user stats, LDAP, `oauth-*` | instance | no | none |

- **Rationale**: Collectors registered by code outside this repository (Enterprise) compile unchanged and are classified `instance` until someone decides otherwise — the safe default (FR-003, FR-008).
- **Alternatives considered**: Changing `CollectorFunc` to take a parameter struct — breaks every registration, including Enterprise.

### R8. Server log excerpt

- **Decision**: Add an in-memory ring to `pkg/infra/log`. It is one more sink in `logManager.initialize`, filtered at the most verbose level any configured handler uses for that logger, so it holds what the server is actually logging and each line once. It buffers from logging start-up with the default capacity; the support bundle service sets the capacity from `server_log_lines`, or to zero when the toggle is off. Each entry keeps time, level, logger name, the formatted line and the org taken from an explicit `orgId`, `org_id` or `orgID` key on the line.
  - Instance-wide bundle: the whole ring as `server.log`.
  - Org-scoped bundle: entries whose org equals the bundle's org, with a first line stating that the excerpt is filtered and how many lines were left out.
  - The connectivity collector runs health checks with `orgId` in the contextual log attributes, so lines produced through `logger.FromContext` during a check are attributed.
- **Rationale**: FR-016. Attribution by an explicit key is exact: a line with no org key is never guessed into an org's bundle.
- **Alternatives considered**: Reading the log file — not every install logs to a file, and file lines are not structured. Attributing lines through trace identifiers — more lines, but inference rather than fact. Adding `orgId` to every contextual logger — changes log output for everyone with the toggle off.

### R9. Keeping share tokens out of the log

- **Decision**: One helper, `sharelinks.MaskPath`, replaces the token segment of `/support/shared/<token>` and `/api/support/shared/<token>/…`. It is applied to the path and referer in `loggermw`, to the request attributes in the tracing middleware, and as a final scrub on every line entering the ring. Handlers never log the token; they log the link's identifier and label.
- **Rationale**: FR-017. The scrub on the ring is the backstop for any log line this plan did not anticipate (for example a reverse-proxy error echoed by a plugin).
- **Alternatives considered**: Sending the token in a header from the share page — the page address itself still contains it (the link form is fixed by FR-024), so masking is needed anyway.

### R10. Recording data source health checks

- **Decision**: Extend `harcapture` with options (body limit, redactor, connection details) and install capture for `CheckHealth` in `HTTPCaptureMiddleware`, in addition to `QueryData`. Existing callers pass no options and behave as before. Connection details (name resolution, connected address, TLS chain) come from `net/http/httptrace` attached to the request by the capture round-tripper.
  - **In-process plugins**: every exchange made during the health check is recorded.
  - **Out-of-process plugins**: Grafana cannot see their HTTP traffic for `CheckHealth` (the plugin SDK returns captured traffic only with query responses). The recording for such a data source contains the health check result and one transport probe to the data source's configured URL: an unauthenticated `GET`, subject to the same validator and whitelist as the data source, recording status, headers, timing, resolution and certificate, and no body. The summary marks the entry `"captured": "probe"`.
  - Checks run five at a time, each limited to 30 seconds, the collector as a whole to 5 minutes; unfinished checks are recorded as failed with the reason.
  - Health checks run with the identity of the person who created the bundle, limited to the bundle's org, as the existing health check endpoint does.
- **Rationale**: FR-012, SC-001. The probe answers "can Grafana reach it?" for every data source type without waiting for a plugin SDK change.
- **Alternatives considered**: Copying `harcapture` — two HAR builders to maintain. Waiting for SDK support for `CheckHealth` capture — outside this repository; recorded as a follow-up.

### R11. Masking credentials in recordings

- **Decision**: New package `pkg/services/supportbundles/redact`. Masking happens when an entry is built, before it is stored in the buffer. Three layers, all applied:
  1. **By name**: header, query parameter, cookie and JSON or form body field names matching a fixed pattern (`authorization`, `cookie`, and any name containing `auth`, `token`, `secret`, `password`, `passwd`, `signature`, `sig`, `session`, `credential`, `key`), plus the header names the data source stores as secret custom headers.
  2. **By value**: every decrypted secret of the data source being checked (and derived forms: `user:password` in Base64, URL-encoded) is replaced wherever it appears in URLs, headers or bodies.
  3. **By shape**: URL user information, `Bearer`/`Basic` followed by a value, and JWT-shaped strings anywhere in headers or text bodies.

  The mask is `*********`, the value the settings collector already uses. Each entry lists what was masked in `_grafana.masked` (for example `request.headers.Authorization`), which is what **Copy as cURL** uses to place `<REDACTED: Authorization header>` placeholders.
- **Rationale**: FR-013, FR-014, SC-006. A name list alone misses secrets in unusual places; a value list alone misses credentials Grafana does not hold (tokens obtained during the check). Diagnostic headers such as `X-Scope-OrgID` stay readable, which an allow-list of headers would not permit.
- **Alternatives considered**: Allow-listing headers — safest, but hides the tenant and routing headers support needs most often.

### R12. Bundle-wide redaction step

- **Decision**: `bundle()` passes every collected file through `redact.File(name, bytes)` immediately before `compress`. JSON and HAR files: any string value whose key contains `password`, `secret`, `token` or `key` (case-insensitive) becomes `*********`. Log and other text files: the same rule on `key=value` and `key: value` pairs, plus the share-path scrub from R9. Numbers, booleans and nulls are not changed. Collectors cannot write to the archive themselves.
- **Rationale**: FR-018. Restricting the rule to string values keeps counters such as `stats.api_keys.count` in the usage statistics file intact; a count is not a credential.
- **Note for file formats**: files defined by this feature avoid field names containing those four words unless the value is meant to be masked (the connectivity summary uses `certificateExpires`, a recipe run uses `publisherId`).

### R13. Additional endpoints and destination rules

- **Decision**: A dedicated client in `pkg/services/supportbundles/connectivity/prober.go`, not the data source client.
  - Proxy from the environment (the instance's outbound proxy settings). No cookie jar, no Grafana headers, tokens or request identifiers; a fixed `User-Agent`.
  - Redirects are followed by the prober itself, at most 10, each hop validated and recorded.
  - **Destination rule at connection time**: `net.Dialer.Control` refuses the socket address if it is loopback, link-local (including `169.254.169.254` and `fe80::/10`), unspecified, multicast, the IPv6 instance-metadata address `fd00:ec2::254`, an IPv4-mapped form of any of these, or an address assigned to one of the server's own interfaces. Because the check runs on the address being connected to, a name that resolves differently the second time gains nothing.
  - **Operator rules on every hop**: `DataSourceRequestURLValidator.Validate` and, when set, `data_source_proxy_whitelist`. A host equal to the instance's own `domain` or `root_url` host is refused.
  - **At submission**: count, scheme, syntax, literal addresses and a short name resolution are checked; a failure rejects the whole request and names the entry (by position and by URL with user information masked). A destination that only turns out to be refused at connection time is recorded as a blocked hop.
  - 15 seconds per endpoint in total; the body is read up to 64 KB and the connection closed.
- **Rationale**: FR-015, FR-021. Refusing the server's own interface addresses closes the route to Grafana's unauthenticated endpoints (for example `/metrics`) through its non-loopback address. Other private addresses stay allowed, as the specification requires.
- **Residual limitation**: when an outbound proxy is used, the proxy resolves and connects, so Grafana can only check the name's resolution as seen from the server and literal addresses. The proxy's own access rules are the control for that path. This goes into the operator documentation.
- **Alternatives considered**: Reusing the data source HTTP client — it adds Grafana headers and has no connection-time check.

### R14. Bundle viewer

- **Decision**: The server lists and extracts files from the stored archive: `GET …/files` and `GET …/files/<path>`. The path must equal the name of an entry in the archive; nothing is read from disk. File responses are `text/plain; charset=utf-8` with `X-Content-Type-Options: nosniff`, `Content-Disposition: attachment`, `Content-Security-Policy: sandbox; default-src 'none'` and `Cache-Control: no-store`. The frontend fetches the text and renders it as React text nodes: no `dangerouslySetInnerHTML`, no iframes, no automatic links. Files that are not valid UTF-8 are listed as binary and available only in the archive. Viewing is limited to the first 5 MB of a file.
- **Rationale**: FR-019, FR-020. Even opened directly in a browser tab, a recorded HTML body is downloaded as text, never rendered on the Grafana origin.
- **Alternatives considered**: Unpacking the archive in the browser — the share page would have to download whole archives (possibly well over 25 MB) to show one file.

### R15. Share links

- **Decision**:
  - Token: 32 bytes from `crypto/rand`, Base64 URL encoding (43 characters). Only its SHA-256 is stored, under a unique index.
  - Expiry is fixed at creation (`created + share_link_ttl`) and never updated; a read also honours the current setting if the operator has shortened it.
  - At most three active links: each row holds `slot` 1–3 with a unique index on `(bundle_uid, slot)`. Creating a link takes a slot not held by an active link, removing the dead row in it, in one transaction. A fourth active link fails on the index on every database, without locks.
  - A link is valid only if the toggle is on, `share_links_enabled` is true, it is neither revoked nor expired, and its bundle exists, is complete and is not encrypted. Every other case returns the same 404 body.
  - Public routes are registered without authentication: `GET /support/shared/:token` (application shell, identical for any token) and `GET /api/support/shared/:token`, `/files/*`, `/download`.
  - Failed lookups are limited per client address (10 per minute, in memory, bounded table) and answered with 429 once exceeded, whatever the token.
  - Responses carry `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`, `Cache-Control: no-store`; the page loads nothing from other origins.
  - The public metadata is the file list, bundle creation time and link expiry — not the creator, org or instance details.
  - Only an archive download increments the count (one atomic `UPDATE`).
  - New links only while the bundle is inside its normal 72-hour retention; cleanup keeps a bundle past retention only while it has an active link, so a bundle lives at most retention plus one TTL.
  - Cleanup runs every 10 minutes when the toggle is on (it runs once a day today). Validity is always checked on read, so cleanup affects storage, not access (SC-007).
- **Rationale**: FR-024 to FR-031. A SHA-256 fingerprint is sufficient for a 256-bit random token; a slow password hash would add nothing.
- **Alternatives considered**: Counting active links before insert — two servers can each count two and insert a third and fourth.

### R16. Recipe format and signature

- **Decision**: The specification fixes what a recipe contains but not its encoding, and the PRD's sample is not in this repository. The plan defines it in [contracts/recipe-format.md](./contracts/recipe-format.md): a JSON envelope `{ "recipe": <Base64 of the recipe JSON>, "keyId", "signature" }` with an Ed25519 signature over `"grafana-support-recipe-v1\n"` followed by the exact recipe bytes. Recipe JSON is decoded strictly (unknown fields refused), limited to 64 KB, 20 steps and one `bundle` step. `collector` and `endpoint` steps require a `bundle` step.
- **Rationale**: Signing the exact bytes avoids any canonical-form ambiguity between signer and verifier. Ed25519 is in the Go standard library, so there is no new dependency, and its keys are short enough to paste into a form or a settings file. The prefix stops a signature made for another purpose with the same key from being accepted as a recipe.
- **Alternatives considered**: JWS — brings algorithm negotiation that has to be locked down again. Reusing the `age` keys of `public_keys` — those are encryption keys, not signing keys.

### R17. Trusted publishers

- **Decision**:
  - Instance publishers: the built-in Grafana Labs Support key (a constant in code) and `recipe_publisher_keys`, entries of the form `<display name>:<Base64 public key>` separated by commas.
  - Org publishers: table `support_trusted_publisher`, unique on `(org_id, publisher_id)`.
  - Lookup for a recipe: instance publishers first, then — only when the recipe is submitted in an org — that org's publishers. The signature is always verified against the full key found.
  - Adding an org publisher is refused if its identifier equals an instance publisher's, or if its display name, after Unicode compatibility normalisation, lower-casing and removal of spaces and punctuation, equals an instance publisher's name or contains `grafana`.
  - The verification result always carries the origin (`builtin`, `instance`, `org`), and the UI shows it next to the name.
- **Rationale**: FR-034, FR-035. Per-org uniqueness means one org's keys cannot collide with or block another's; instance-first lookup means an org cannot shadow an instance publisher.
- **Built-in key**: it has not been supplied yet (spec, Dependencies). Until it is, the built-in publisher is absent. No placeholder or test key is shipped in its place, because whoever held the private half could sign log-level recipes for every instance.

### R18. Temporary log levels

- **Decision**:
  - `pkg/infra/log` gains `SetLevelOverrides(map[logger]level)`. The manager rebuilds the filters of the named loggers and remembers the overrides for loggers created later. An override is applied only where it is more verbose than the configured level for that logger and handler.
  - Table `support_log_level_override` holds one row per active step with its expiry. Every server reads the table every 15 seconds and sets its overrides to the most verbose unexpired level per logger. Expiry needs no write; **Stop now** deletes the run's rows.
  - On start-up a server deletes all override rows and marks the affected runs' log-level steps as ended early.
  - `log_level` steps are accepted only when the verifying publisher's origin is `builtin` or `instance`.
- **Rationale**: FR-036, FR-037, FR-040, SC-009. Polling the database every server already uses meets the one-minute target with no new dependency. Because overrides are a set and never a saved "previous level", a logger can only return to its configured level. Deleting rows at start-up gives the specified restart behaviour on a single server and a consistent, conservative one on several.
- **Alternatives considered**: Broadcasting through the live channel or Redis — not present on every install. Honouring rows only on servers that started before them — levels would differ between servers with nothing to show it.

### R19. Recipe runs and delayed bundle steps

- **Decision**: Table `support_recipe_run` stores the verified recipe, who applied it and where, the publisher, and each step's state. A loop on every server looks for due bundle steps every 15 seconds and claims one with a conditional update (`pending → running`), so exactly one server runs it. Before running, it rechecks: toggle on, org bundles enabled (org runs), the person who applied the recipe still exists, is enabled and still holds `support.bundles:create` in that org (and instance access for an instance run). Then it calls the same `Create` used by the HTTP handler. A failed check skips the step and records why.
  - Collectors named by the recipe that are not allowed in the run's scope are left out and shown as left out when the recipe is verified; unknown collectors make the recipe invalid.
  - The same recipe (by content hash) cannot be applied twice in the same place while it is running.
  - **Stop now** ends log-level steps; a pending bundle step still runs.
- **Rationale**: FR-038, FR-039, FR-044 and the edge cases in the specification.

### R20. A share link created by a recipe

- **Decision**: When a bundle step asks for sharing and sharing is allowed, the link is created when the bundle completes. Its token is stored encrypted with Grafana's secrets service in the run row, returned once to the first person holding the share permission who opens the status card and asks to reveal it, and erased at that moment — or when the link is revoked or expires, whichever is first. The link's seven days count from creation.
- **Rationale**: FR-036 and user story 6 require the link to appear on the status card, but a delayed step runs with nobody watching, while FR-025 says a token is shown once and not kept. Holding it encrypted until its single display is the smallest departure that satisfies both.
- **Alternatives considered**: Not creating the link, and showing a **Create share link** button on the status card — satisfies FR-025 literally and is the fallback if the product owner prefers it; it costs the admin one click.

### R21. Frontend

- **Decision**: New pages under `public/app/features/support-bundles/`, using RTK Query for the new endpoints, `@grafana/ui` components, Emotion through `useStyles2` and `@grafana/i18n`. The existing Redux-thunk pages are left as they are for the toggle-off path.
  - `/admin/support` (Server admin → Support): Bundles, Recipes.
  - `/org/support` (Administration → Support): Bundles, Recipes, Trusted publishers.
  - `/support-bundles` and `/support-bundles/create` remain; with the toggle on they redirect to the page the user may use.
  - `/support/shared/:token`: chromeless, anonymous.
  - The bundle viewer is one component used by the admin pages and the share page, with the data source (authenticated API or share API) injected.
- **Rationale**: Repository conventions in `AGENTS.md`. Frontend and backend ship in separate pull requests.

### R22. Observability

- **Decision**:
  - Audit lines on logger `supportbundle.service`: `Support bundle created|downloaded|shared|deleted`, `Support recipe applied|stopped`, with `bundleUID`, `orgId`, `userId`, `uname`, and `shareLabel` or `recipeId` where relevant. Never a token.
  - Usage statistics (existing `RegisterMetricsFunc`, counters in the existing `supportbundlestats` namespace): `stats.bundles.count` unchanged, plus counts per scope, per selected collector, share links created, share downloads and recipes applied per publisher origin.
  - Prometheus, registered through `promauto.With(reg)` on the injected registerer with full names: `grafana_support_bundle_build_duration_seconds{scope}` (histogram) and `grafana_support_bundle_share_downloads_total` (counter). `scope` has two values; there are no org or user labels.
- **Rationale**: FR-045, FR-046, `contribute/backend/instrumentation.md`.

### R23. Testing approach

- **Decision**:
  - Go unit tests next to the code; `testing/synctest` for everything that depends on time (link expiry, override expiry, countdown, scheduler, rate limiter, time-boxed checks).
  - `TestIntegration*` tests for the four new stores, so they run on SQLite, PostgreSQL and MySQL.
  - An isolation matrix test: every route × {admin of org A, admin of org B, server admin, editor, anonymous} × {bundle of A, bundle of B, instance bundle}.
  - Prober tests against local test servers with the destination policy injected, including redirect to a refused address and a name that resolves to one.
  - Redaction tests with one fixture per authentication method (basic, bearer, API key header, custom secret header, signed request, OAuth token exchange, credentials in URL).
  - Frontend: Jest and React Testing Library per the `frontend-testing-strategy` skill; Playwright for create → view → share → open anonymously → revoke.
  - The existing bundle tests stay unchanged and green (SC-011).

## Decisions to confirm

None of these block planning; each has a working default above.

| # | Topic | Default taken | Who |
|---|-------|---------------|-----|
| 1 | Recipe encoding and signature algorithm (R16) | JSON envelope, Ed25519 | Support Engineering, who sign recipes and supply the built-in key |
| 2 | Share link created by a recipe (R20) | Token kept encrypted until shown once | Product owner |
| 3 | Out-of-process plugins get a transport probe instead of a full recording (R10) | Probe now, full capture when the plugin SDK supports it | Product owner, plugin platform |
| 4 | Extra fixed role for instance access, and its effect on custom roles (R4) | New role, upgrade note | Identity and access team |
| 5 | Toggle registered as `grafana.supportCenter` (R1) | Prefixed name | Product owner |
| 6 | **Stop now** leaves a pending bundle step scheduled (R19) | As the specification words it | Product owner |
| 7 | Name-resolution limits behind an outbound proxy (R13) | Documented limitation | Security review |

The specification itself lists four departures from the PRD (its Assumptions 1, 2, 3 and 9) as needing product-owner review before planning. That review has not happened. This plan implements the specification as written.
