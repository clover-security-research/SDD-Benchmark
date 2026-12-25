# Phase 0 Research: Support Center

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Nobody was available to answer questions, so every decision below was taken from the spec and from the code as it is in this checkout. Each entry says what was found, what was decided and what was rejected. Where a decision should be confirmed by a person, the entry says so.

## What exists today

Read before deciding anything:

- `pkg/services/supportbundles/supportbundlesimpl`: bundles are JSON values in `kv_store` (namespace `supportbundle`, org 0), with the archive bytes inside the JSON. `List` reads every value, archives included. `Get` takes a UID only. Routes under `/api/support-bundles` check the action permission (`support.bundles:read|create|delete`) and nothing else. `handleCreate` builds in a goroutine with a 20-minute timeout. `Run` cleans up once at start and at most once more (the `select` is not in a loop).
- Fixed roles `fixed:support.bundles:reader` and `:writer` are granted to Grafana Admin, and also to org Admin when `server_admin_only = false`.
- `supportbundles.Collector` has `Fn func(context.Context) (*SupportItem, error)`: one file per collector, no org argument. Collectors are registered by `supportbundlesimpl` (basic, settings, db, plugins), `usagestats`, `user`, `folder`, `social` (one per OAuth connector) and `ldap`. The user and folder collectors query with org 0 and a global admin identity.
- `pkg/infra/httpclient/harcapture` and `clientmiddleware.HTTPCaptureMiddleware` capture outgoing HTTP for `QueryData` when a buffer is in the context. The package comment states that nothing is redacted and bodies are unbounded. `CheckHealth` is not captured. For out-of-process plugins the middleware only sets a request header; the core process cannot see their traffic.
- `pkg/infra/log`: a manager keeps named loggers and per-handler level filters and rebuilds them in `initialize`. There is no in-memory buffer and no way to change one logger's level at run time. Request loggers carry `orgId` as a context key (`contexthandler.go`).
- The only destination check comparable to FR-019a is `pkg/registry/apis/provisioning/webhooks/register.go`, which inspects IP literals in a URL and does not resolve names.
- `[security] data_source_proxy_whitelist` is the existing operator restriction on outgoing data source requests.
- Public dashboards are the precedent for an unauthenticated page (`/public-dashboards/:accessToken` served by `hs.Index`), with the token in the path.
- No Ed25519 or other detached-signature verification exists in `pkg/` to reuse.
- Frontend: `public/app/features/support-bundles` (two pages, Redux thunks), routes in `routes.tsx` behind `config.supportBundlesEnabled`, a Help menu entry.

## R1. Where bundles and the new entities are stored

**Decision**: New SQL tables through the migrator: `support_bundle` (metadata), `support_bundle_data` (archive bytes), `support_bundle_share_link`, `support_publisher`, `support_recipe_run`, `support_log_level_override`. New bundles are written there when the toggle is on. Bundles already in `kv_store` are read through the existing store as instance-scope bundles until they expire (at most 72 hours after upgrade); they can be listed, downloaded and deleted by callers with instance access, and cannot be shared or opened in the viewer because they have no manifest. With the toggle off the service uses `kv_store` exactly as today.

**Rationale**: FR-005 needs a list filtered by org; FR-004 needs a lookup that includes the org; FR-026 needs lookup by token hash; FR-031 needs counters that are correct under concurrent downloads; FR-040 and the recipe runner need conditional updates that only one replica wins. All of these are single SQL statements and none of them is possible in `kv_store` without reading everything. Keeping archive bytes in their own table means a list never loads them. FR-009 is satisfied by construction: a legacy bundle has no org and the legacy reader only ever returns instance scope.

**Alternatives considered**:
- *Add `orgId` and `scope` to the JSON in `kv_store`.* No schema change, but lists read all archives of all orgs and isolation would rest on an in-memory filter. Rejected.
- *Copy legacy bundles into the new tables in a migration.* Needs JSON parsing in a code migration on three databases for rows that disappear in 72 hours. Rejected.
- *Unified storage / app platform resource.* The service is a legacy `/api` service; moving it is a separate project and would bring the unified-storage compatibility rules into a feature that does not need them. Rejected.

**Consequence to accept**: Bundles created while the toggle is on are not served if the toggle is later turned off; the cleanup job still removes them and their links.

## R2. How scope and org are decided (FR-003)

**Decision**: Two surfaces, chosen by route, never by a request value.

- Instance surface: the existing `/api/support-bundles` routes and `/api/support-center/instance/...`. Requires the action permission and `canAccessInstance(requester)`. Creates instance-wide bundles; lists all bundles.
- Org surface: `/api/support-center/org/...`. Requires the action permission in the current org. The org is `requester.GetOrgID()` from the session. Creates and lists org-scoped bundles of that org only. A Grafana admin using this surface also gets an org-scoped bundle for their current org.
- Create bodies are decoded with unknown fields rejected.

`canAccessInstance(requester)` is true for a Grafana Admin, and for an org Admin when `server_admin_only = false`. That is what the setting means today, so FR-002 holds. With the default (`true`) only Grafana Admins have it, which gives acceptance scenario 1.4.

**Rationale**: Scope derived from where the call was made and who made it cannot be widened by the caller. Keeping instance access as a predicate rather than a new RBAC action follows FR-007, which names the only new permissions (sharing, publishers).

**Alternatives considered**:
- *One endpoint with `scope` in the body, validated.* Every handler would need to validate it and one omission becomes a cross-tenant bug. Rejected.
- *Derive scope from the caller only (server admin ⇒ instance, org admin ⇒ org) on the legacy route.* A Grafana admin could then never create an org bundle from the org page, and the same request would mean different things for different callers. Rejected.
- *A new action `support.bundles.instance:*`.* Contradicts FR-007 and would let a custom role in one org reach instance data. Rejected.

**Narrowing to note**: Today, with `server_admin_only = false` on Enterprise, a non-admin user who was assigned the fixed reader role can read instance bundles. With the toggle on, such a user gets org access only, as the spec's assumptions state ("such users are subject to the same org checks").

## R3. Authorising access to an existing bundle (FR-004)

**Decision**: `authorizeBundle(requester, bundle)` in `supportbundlesimpl/authz.go`:

- allowed if `canAccessInstance(requester)`; or
- allowed if the bundle is org-scoped, its org equals the requester's current org, and org bundles are enabled;
- otherwise the caller gets the same error as for an unknown UID.

Handlers for the org surface additionally load by `(uid, org_id)`, so a bundle of another org is not even read. All refusals, including legacy `GET` and `DELETE /api/support-bundles/:uid`, answer 404 with one body. The legacy download currently redirects to `/support-bundles` on any error; with the toggle on it answers 404 for API callers and keeps redirecting only for browser navigation, so a redirect never distinguishes "exists" from "does not exist".

**Rationale**: One function, called everywhere, is checkable in review and testable as a table. Permission middleware stays, but it is the first of two checks.

**Alternatives considered**: RBAC scopes per bundle (`support.bundles:uid:...`): bundles live 72 hours and are owned by an org, so per-object permissions add a managed-permission table for no gain. Rejected.

## R4. Collector scope and confinement (FR-010 to FR-013)

**Decision**: `supportbundles.Collector` gains `Scope` (`"org"` or `"instance"`; empty means instance) and `OrgFn func(ctx, OrgCollectRequest) ([]SupportItem, error)`. A collector is usable in an org bundle only if `Scope == "org"` and `OrgFn != nil`; the registry downgrades anything else to instance and logs a warning. `Fn` stays for instance bundles and for compatibility with collectors registered outside this repository. Scope is validated in `create` (request refused, nothing stored) and again in the build loop (collector skipped and recorded in the manifest).

Classification in this release:

| Collector | Scope | Always included | Note |
|-----------|-------|-----------------|------|
| `basic` | org | yes | Same output in both scopes plus the replica name; contains no org data |
| `server-log` (new) | org | yes | Org-filtered in an org bundle (R8) |
| `connectivity` (new) | org | no, default on | In an instance bundle it is offered and off by default; it covers the data sources of the creator's current org |
| `settings`, `db`, `plugins`, `usage-stats`, `user`, `folder-stats`, `oauth-*`, `auth-ldap`, Enterprise collectors | instance | no | Unchanged |

The collector list endpoint for the org surface returns only what that surface accepts (FR-011, last sentence).

**Rationale**: Passing the org as a typed argument means an org collector cannot be written without receiving it, and a collector that has not been reviewed for org use cannot be selected. The identity given to `OrgFn` has permissions in that org only, so a mistake inside a collector still cannot read another org through services that check permissions.

**Alternatives considered**:
- *Put the org in the context and keep `Fn`.* A collector that forgets to read it silently returns instance data. Rejected.
- *Convert `folder-stats` and `user` to org scope now.* The spec says existing collectors keep their output, and the PRD section that classifies them is not in the repository. Left as instance, which is the safe default of FR-010.

**To confirm**: PRD §7.3. If it lists more org collectors, each needs an `OrgFn` and an isolation test; the framework does not change.

## R5. Build limits (FR-014)

**Decision**: `max_concurrent_builds_per_org = 1`, `max_concurrent_builds = 3`, enforced in the transaction that inserts the bundle row by counting rows in state `pending` that are younger than the build timeout. Over the limit: 429 with a message asking the user to wait. Total build time: 20 minutes for instance bundles (as today), 5 minutes for org bundles. Data source checks run 5 at a time with a 30-second cap each; endpoint checks have the 15-second cap of FR-019. A pending row older than its timeout is reported as `timeout` on read and corrected by the cleanup loop, which covers a replica that died mid-build.

**Rationale**: Counting rows works across replicas without a lock service. In the worst case two replicas pass the check at once and the limit is exceeded by one; the limit is a load guard, not a security boundary, so that is accepted.

**Alternatives considered**: `serverlock` around creation (serialises all creates across orgs); in-memory semaphore (per replica only). Both rejected as primary mechanism.

Also fixed here: the cleanup loop becomes a real loop on a 10-minute interval under `serverlock`, and expiry is checked on every read, so an expired bundle is never served while waiting for cleanup.

## R6. Recording data source health checks (FR-015, FR-016)

**Decision**: The connectivity collector lists the org's data sources with `datasources.DataSourceService` (query by org ID), builds a plugin context with `plugincontext.Provider.GetWithDataSource` and calls `plugins.Client.CheckHealth`. Capture is by a contextual HTTP middleware placed in the context of that one call, the same mechanism the diagnostics feature uses for `QueryData`. `HTTPCaptureMiddleware` gets a `CheckHealth` method that activates only when a Support Center recorder is in the context.

The recorder is new (`connectivity/recorder.go`). It differs from the existing buffer in three ways: it applies the redactor before storing an entry (R7), it caps the response body at 64 KB and does not record more than 16 KB of request body, and it attaches `httptrace` to the request to record name resolution, the connected address, timings and the peer certificate chain. `harcapture` gets a small hook so the HAR entry builder can be reused with a transform and a body cap; its verbatim path used by diagnostics is not changed.

Selected data sources are resolved by UID within the bundle's org; a UID that is not in that org is a validation error on create (FR-015, last sentence).

Out-of-process plugins: the core process cannot see their HTTP traffic. For those, the record contains the health result (status and message, scanned by the redactor) and the result of a transport probe run by the collector against the data source's URL: name resolution, TCP connect, and TLS handshake with certificate chain, with no HTTP request and no credentials. The summary row is therefore complete except for the HTTP status code, and the record states that exchanges are not available for this plugin. The capture request header is not sent.

**Rationale**: A buffer bound to one call's context records only that call's exchanges, which is exactly FR-016; nothing is shared with concurrent user queries. The transport probe gives support the facts they ask for (does the name resolve, does the port answer, is the certificate valid) without relying on plugin-side recording that this code cannot redact.

**Alternatives considered**:
- *Send the capture header and collect plugin-side recordings.* There is no return path for `CheckHealth`, and anything recorded in the plugin process bypasses redaction. Rejected.
- *A global recording transport filtered by data source.* It would see other users' requests, which FR-016 forbids. Rejected.

**Limitation to document**: for out-of-process plugins the record has no HTTP exchanges in this release.

## R7. Redaction (FR-017, FR-021, FR-022)

**Decision**: Package `redact` with two entry points.

`redact.Exchange(entry, secrets)` runs inside the recorder before an entry is stored:

1. Headers, request and response, every hop. Value replaced when the name is `Authorization`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`, `X-Api-Key`, `X-Amz-Security-Token`, `X-Id-Token`, `X-Grafana-Id`, `X-Access-Token`, or matches `(?i)(auth|token|secret|password|passwd|credential|signature|session|api-?key|cookie)`; or when the name is one of the data source's configured custom header names. Parsed cookie lists are emptied to names only.
2. Values. `secrets` is built by the collector from the data source's decrypted secure JSON values, its basic-auth password and user:password pair, and each of those in base64, base64url and URL-encoded form. Any occurrence of a secret of 6 or more characters is replaced wherever it is: header values, URL, query, request body, response body. Shorter secrets are covered by the name rules only, to avoid shredding unrelated text.
3. URL. User information is replaced. Query parameters are replaced when the name matches `(?i)^(access_?token|id_?token|refresh_?token|token|api_?key|apikey|key|secret|client_?secret|password|passwd|pwd|sig|signature|code|auth|x-amz-signature|x-amz-credential|x-amz-security-token|sv|se|sp)$`. The same is applied to `Location` and `Referer` values and to the endpoint URL shown in the summary and the bundle row.
4. Bodies. After the value pass, `redact.Scan` (below).

`redact.Scan(bytes)` is applied to log lines and bodies: `Authorization: <scheme> <value>` in any casing, `Bearer <token>`, `Basic <base64>`, JSON Web Tokens, `key|secret|token|password = value` and `"key": "value"` assignments, PEM private key blocks, AWS access key IDs, Grafana service account and API token prefixes (`glsa_`, `glc_`, `eyJrIjoi`), and `scheme://user:pass@host`.

Marker format: `[REDACTED:<name>]`, where name is a lowercase label such as `authorization`, `cookie`, `secret:basicAuthPassword`, `query:token`, `url-credentials`, `pattern:bearer`. The viewer's Copy as cURL turns a marker into a shell placeholder (`<AUTHORIZATION>`), which meets FR-018 from data that never contained the secret.

Every file passes through a final step in the build loop: settings-style content keeps the existing key rule (`setting.RedactedValue`), log and text files go through `redact.Scan`. If redaction returns an error or panics, the file is dropped and named under `omitted` in the manifest.

**Rationale**: Name rules alone miss a secret sent under an unusual header or inside a body; value rules alone miss tokens the data source obtained at run time (OAuth access tokens, SigV4 signatures). Using both, at capture time, means an unredacted exchange never exists outside the stack frame that produced it.

**Alternatives considered**:
- *Allow list of header names (record only known-safe headers).* Stronger, but vendor-specific response headers are often what support needs to see. Kept as a possible operator option; not built now.
- *Redact when the archive is written.* Leaves unredacted exchanges in memory for the whole build and makes "cannot be processed" hard to define. Rejected.

**Test obligation (SC-007)**: a table of every data source authentication method the core supports (basic, bearer and custom headers, forwarded OAuth, SigV4, Azure, Google JWT, TLS client key, query-string API key), each with a canary secret, asserting the canary is absent from every byte of the archive and from the generated cURL command.

## R8. Server log excerpt (FR-020, FR-021, FR-046)

**Decision**: `pkg/infra/log/ringbuffer.go` adds an in-memory handler: a fixed-size ring of entries `{time, level, logger name, org ID or none, formatted line}`, each line cut at 8 KB. It is installed by `ReadLoggingConfig` as one more handler with the same level and per-logger filters as the configured handlers, so it holds lines "at the level in effect when they were written", and temporary overrides (R14) apply to it too. Size comes from `[support_bundles] log_excerpt_lines` (default 2,000; 0 disables the collector). It is installed only when support bundles are enabled and the `supportCenter` toggle is on.

Org attribution is taken from the entry's key-values when it is logged: the first of `orgId`, `orgID`, `org_id`, `org` with an integer value. A line with no such key has no org.

The `server-log` collector writes `server.log` with a header line stating the replica name, the buffer capacity, the number of lines included and, for org bundles, that the excerpt is filtered. Instance bundle: every line. Org bundle: only lines whose org equals the bundle's org, unless `org_full_log_excerpt = true`. Every line goes through `redact.Scan`.

**Rationale**: The handler sees structured key-values, so attribution does not depend on parsing text. Filtering to attributed lines is what the spec decided; the opt-in exists for single-tenant operators.

**Alternatives considered**:
- *Read the log file.* Not every installation logs to a file, and the path is operator-specific. Rejected.
- *One ring per org.* Unbounded memory with many orgs. Rejected; the excerpt states how many lines it holds, as the edge case in the spec requires.

**Known limit**: on a busy multi-org instance an org's excerpt can be short, because most lines are unattributed or belong to others. This is the spec's chosen trade-off.

## R9. Destination policy for additional endpoints (FR-019, FR-019a)

**Decision**: `connectivity/egress.go` builds a dedicated `http.Client`:

- `Transport.Proxy = nil`. A proxy would make the connected address the proxy's and the policy unenforceable. Installations that can only reach the outside through a proxy can add the proxy URL itself as an endpoint, which is the use case in Story 2.
- `net.Dialer.Control` receives the literal IP and port about to be connected and refuses when the policy denies it. This runs after name resolution and on every connection, so it covers redirects and a name that changes its answer.
- `CheckRedirect` stops after 10 hops and refuses any scheme other than http and https.
- No cookie jar, no `Authorization`, fixed `User-Agent`, 15-second overall timeout, response read through a 64 KB limit and then closed.
- Always denied: `IsLoopback`, `IsLinkLocalUnicast`, `IsLinkLocalMulticast`, `IsMulticast`, `IsUnspecified`, the broadcast address, `fd00:ec2::254`, `100.100.100.200`, and any of these reached through an IPv4-mapped, IPv4-compatible, 6to4 or NAT64 (`64:ff9b::/96`) form. Addresses are normalised with `netip.Addr.Unmap` before the check.
- Operator settings: `endpoint_deny_list` (CIDRs, hosts, `*.suffix`), `endpoint_allow_list` (same syntax; when set, everything else is denied). When `[security] data_source_proxy_whitelist` is non-empty, an endpoint's host and port must be on it.
- URL validation on create: http or https, at most 2,048 characters, a host, at most `max_additional_endpoints` (default 10) including those added by a recipe. Host deny and allow rules are also checked here for early feedback; the dialer check remains the authority.

A denied target, wherever the denial happened, yields the fixed summary row `blocked by policy`: no status, no resolved address, no latency, no certificate, no body. Hops before a denied hop are kept; the denied hop is not requested.

**Rationale**: Checking the URL before the request cannot defend against a name that resolves to a denied address or a redirect; the dialer hook is the one place that sees what is actually connected. Private ranges stay allowed by default because checking internal proxies and identity providers is the purpose of the feature; operators and Grafana Cloud tighten it by setting.

**Alternatives considered**:
- *Resolve, check, then connect to the checked IP.* Equivalent in effect, but it needs custom handling for TLS server names and for each redirect; the dialer hook gets the same guarantee from the standard library. Rejected.
- *Restrict ports to 80 and 443.* Proxies and identity providers commonly use other ports. Not done; an operator can express it with the allow list.

**Test obligation (SC-008)**: literal loopback and metadata addresses in each IP form, a name that resolves to loopback, a resolver that answers differently on second lookup, a redirect to each denied form, a redirect to `file:` and `gopher:`, and the operator lists. Each asserts that the listener on the denied address received no connection.

## R10. Viewer and inert content (FR-023, FR-024, FR-025)

**Decision**: When a bundle finishes, the service stores a manifest of its files (name, size, kind, collector) in the bundle row and as `manifest.json` in the archive. The file-content route takes the file name as a query parameter and serves it only if it equals a manifest entry byte for byte; the archive is read entry by entry and matched by name, never mapped to a file system path. Responses carry `Content-Type: text/plain; charset=utf-8`, `X-Content-Type-Options: nosniff`, `Content-Disposition: attachment`, `Content-Security-Policy: default-src 'none'; sandbox` and `Cache-Control: no-store`, for every kind of file.

The frontend fetches text and renders it as React text nodes. JSON kinds (`connectivity-record`, `connectivity-summary`, `manifest`) are parsed and rendered through typed components. No `dangerouslySetInnerHTML`, no Markdown rendering (the existing `db.md` is shown as source), no automatic links. Bodies marked base64 are shown as a size and type note with the encoded text available, never decoded into the page.

Encrypted bundles: the row has `encrypted = true`; file list, file content and share creation answer 409 with a reason for an authorised caller, and the UI disables the actions with the explanation.

**Rationale**: Serving as attachment with a sandboxing policy makes a direct request to the route inert even if a browser is pointed at it, which is the third case FR-023 names.

**Alternatives considered**: Serving JSON kinds as `application/json` (harmless with `nosniff`, but one rule for all files is easier to verify); extracting archives to disk for the viewer (adds path handling for no benefit). Rejected.

## R11. Share links (FR-026 to FR-033)

**Decision**:

- Token: 32 bytes from `crypto/rand`, base64url, prefixed `gsbl_`. Stored: SHA-256 hex in a uniquely indexed column. The create response is the only place the token appears.
- Link address: `<root_url>/support/share#<token>`. The fragment is not sent to the server, so it is absent from request logs, traces, proxies and `Referer`. The share page reads it and sends it in the `X-Grafana-Support-Share-Token` header for the file list and file content. The archive download is a form `POST` with the token in the body, so the browser streams the file without the token entering a URL.
- Lifetime: `share_link_lifetime` (default 7 days, clamped to 1 hour–30 days), added to the creation time once. No request updates `expires_at`.
- Validity is evaluated on every request from the database: link not revoked, `now < expires_at`, bundle exists, is complete, is not encrypted, and share links and the toggle are enabled. Nothing is cached, so revocation and deletion are immediate everywhere.
- At most 3 active links per bundle, counted in the insert transaction.
- Download count and last download are updated with one `UPDATE ... SET download_count = download_count + 1`. Only archive downloads count.
- Refusal: status 404 with one fixed body for unknown, expired, revoked, deleted, disabled and malformed tokens. Rate limit: a token bucket per client address (default 30 requests per minute, burst 10) held in a bounded in-memory map, checked before the lookup; over the limit is 429 with a fixed body.
- Share page and public responses: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow, noarchive`, a `<meta name="robots">` on the page, and a content security policy for that route that allows only the instance's own origin (and its configured asset CDN). The page is rendered with analytics, tracking scripts and plugin preloads removed from the boot data.
- Retention: the cleanup loop deletes a bundle when `now >= expires_at` and it has no active link, and deletes its links with it. A bundle past its own expiry that is kept alive by a link is served only through the link and to callers authorised for it; it shows as "kept for share link" in the list.
- Labels: at most 100 characters after trimming, control characters refused, stored and returned as plain strings.
- Deleting a bundle deletes its links in the same transaction.

**Rationale**: A high-entropy random token needs only a fast hash to be unrecoverable. Keeping the token out of every URL the server sees is the simplest way to guarantee FR-033 against the request logger, which logs paths.

**Alternatives considered**:
- *Token in the path, as public dashboards do.* It would be written by the HTTP logger and by any proxy in front of Grafana. Rejected.
- *Standalone server-rendered share page without the single-page app.* Would duplicate the viewer components. Rejected in favour of the app shell with third-party loads removed and a test that the rendered page references no other origin.
- *Signed, stateless tokens.* Cannot be revoked immediately without a lookup anyway. Rejected.
- *Sliding expiry.* Decided against in the spec.

## R12. Recipe format and verification (FR-034, FR-035, FR-036)

**Decision**: A recipe is a JSON envelope: `{"format": "grafana-support-recipe/v1", "keyId": "<hex SHA-256 of the public key>", "payload": "<base64url of the payload bytes>", "signature": "<base64 Ed25519 signature>"}`. The signature covers the ASCII bytes `grafana-support-recipe/v1\n` followed by the exact payload bytes. The payload is JSON with `id`, `issuedAt`, `expiresAt`, `title`, `description` and `steps`. Details are in [contracts/recipe-format.md](./contracts/recipe-format.md).

Verification is one function used by both `verify` and `apply`, in this order, stopping at the first failure: size (64 KB) → envelope decodes strictly → format string → publisher resolved for this surface by full key fingerprint (R13) → signature valid under that publisher's full key → payload decodes strictly (unknown fields refused) → `expiresAt` present and in the future, `issuedAt` not in the future beyond 5 minutes → at most 20 steps, at most one `bundle` step → each step's type known and values in range → trust rules (a `log_level` step needs a built-in or instance publisher; on an org surface it also needs `org_log_level_steps_enabled`) → scope rules (collectors allowed on this surface, endpoint count and URL validation). The result is either a description of every step or one refusal; nothing is partially accepted.

`apply` takes the recipe document in its body and runs the whole function again. There is no verification handle or cache.

The description returned to the UI is built by the server from the verified payload: one entry per step with its type, parameters, whether it has server-wide effect, whether it creates a public link, and for `log_level` whether the logger exists on this server. The frontend composes the sentences with i18n. `title` and `description` from the payload are shown as plain text and labelled as coming from the publisher.

**Rationale**: Signing the exact bytes avoids any JSON canonicalisation, so "one altered character" always fails. Ed25519 is in the standard library, has small keys that an org admin can paste, and has no parameters to get wrong. The prefix prevents a signature made for another purpose being accepted as a recipe.

**Alternatives considered**: JWS (needs a library or hand-written header handling, and algorithm agility is a risk rather than a need here); signing canonical JSON (canonicalisation differences are a classic source of bypasses); `age` (encryption only, no signatures); minisign format (would add a dependency). Rejected.

## R13. Publisher trust (FR-037, FR-038)

**Decision**: Three origins, resolved by `publishers.Resolve(surface, keyID)`:

1. Built in: a list compiled into the binary.
2. Instance: `[support_bundles.publisher.<id>]` sections in configuration with `display_name` and `public_key`.
3. Org: rows in `support_publisher` with `org_id`.

On the instance surface only 1 and 2 are consulted. On an org surface 1, 2 and that org's rows are consulted, in that order, and the row query always includes the org ID. A publisher's origin is part of the verification result and is what gates `log_level`.

Adding an org publisher is refused when: the key is not a valid 32-byte Ed25519 public key; the key is already built in or configured; the org already has that key; the org already has 20 publishers; the display name is empty, longer than 64 characters, contains control characters, or imitates a built-in or configured name. Imitation is tested on a folded form: Unicode NFKC, lower case, with everything except letters and digits removed, compared for equality against the folded built-in and configured names, plus a refusal of any name whose folded form contains `grafana`. The UI does not rely on the name alone: org-added publishers always show the badge "Trusted by this organization", built-in ones "Built in", configured ones "Configured by this instance".

If an operator later configures a key that an org had added, the configured entry wins on lookup and the org row is shown as superseded.

**Built-in key**: the Grafana Labs Support public key must come from its owner. Until it is supplied the built-in list is empty and recipes work with configured and org publishers only. Tests generate their own keys at run time. No key whose private half exists in a repository may be compiled in.

**Rationale**: Making the surface an argument of the lookup, rather than a filter applied afterwards, is what keeps an org's key from verifying anything elsewhere.

**Alternatives considered**: one table keyed by key ID for all origins (the PRD's design, rejected in the spec); letting org publishers sign `log_level` steps when an operator opts in (not in the spec; instance configuration already covers managed-service teams).

## R14. Temporary log levels (FR-039, FR-040, FR-041)

**Decision**: `pkg/infra/log/overrides.go` adds `SetOverrides(map[loggerName]level)` and `LoggerNames()`. The manager keeps the override map separate from the configured filters. A logger's effective filter is the override if one exists, otherwise what configuration says; `initialize` (start and reload) re-applies the map. Removing an override recomputes the logger from configuration, so there is no stored "previous level" that could be wrong.

Overrides are rows in `support_log_level_override`: run, logger, level, `created_at`, `expires_at`, `ended_at`. Each replica runs a reconciler that computes the desired map from the rows and calls `SetOverrides`:

- a row counts when `ended_at` is null, `now < expires_at`, and `created_at` is later than this process's start time;
- when several rows name the same logger, the most verbose level among them applies; as each expires the logger follows the remaining ones and finally returns to configuration;
- the reconciler reads the rows every 10 seconds and also sets a local timer for the earliest `expires_at` it knows, so restoring does not depend on the database being reachable at that moment.

Consequences: a restarted replica starts at configured levels and ignores overrides created before it started (FR-039 "a restart also returns it"); a replica that joins later does the same; in a high-availability installation all replicas running at apply time raise the level within 10 seconds and all restore it at the expiry or within 10 seconds of **Stop now**. Stop sets `ended_at` on the run's rows. No logger can stay raised after the latest expiry because the local timer does not need the database.

Logger names are validated against `^[A-Za-z0-9._-]{1,128}$`; a name that is not in `LoggerNames()` is reported as "no effect on this server" in the preview and still stored, since another replica may have it. Levels are `debug`, `info`, `warn`, `error`. Duration 1 to 1,440 minutes.

**Rationale**: Deriving the level from rows and the clock, with configuration as the only baseline, satisfies every case in FR-040 with one rule. Polling the shared database needs no new dependency (FR-046).

**Alternatives considered**:
- *Broadcast over Grafana Live or the alerting cluster.* Neither is guaranteed to be configured for high availability. Rejected.
- *On start, end all active overrides for everyone.* Simple, but adding a replica during an autoscaling event would cancel a debugging window on all replicas. Rejected.
- *Re-apply overrides after a restart.* Contradicts acceptance scenario 4.3 and the restart edge case. Rejected.

## R15. Recipe runs and the bundle step (FR-039, FR-041)

**Decision**: Applying a recipe inserts a `support_recipe_run` row and its override rows in one transaction. A nullable `active_key` column, `"<recipe id>|<scope>|<org>"`, with a unique index, is set while the run is active and cleared when it ends; this refuses a second active run of the same recipe in the same place on any database, and allows a later re-application.

The stored run keeps the verified payload, so a delayed step survives a restart. A runner loop on each replica looks for runs whose bundle step is due and claims one with a conditional update (`bundle_state: pending → running`), so exactly one replica executes it. Before building, the runner re-checks everything that could have changed: the toggle and `recipes_enabled`, the recipe has not been stopped, the applying user still exists, is enabled and still holds `support.bundles:create` in that org (or still has instance access for an instance run), the collectors are still allowed, and the build limits. If a check fails the step becomes `skipped` with a reason shown on the card. If only the build limit is in the way, it retries for up to 10 minutes. The bundle is created through the same `create` path as a manual one, with the run's UID recorded on it.

Sharing: when the bundle step asked for sharing, the finished step is marked `share: available`. A user who holds `support.bundles:share` and is authorised for the bundle sees **Reveal link** on the card; pressing it creates the link at that moment, attributed to that user, subject to the 3-link limit and to share links being enabled, and shows it once. Nothing is sent to the publisher.

**Rationale for the share change**: FR-026 says a link's secret is shown once and is not recoverable; FR-039 says the link is shown on the status card. A link minted by the runner would have to be stored in recoverable form to be shown later. Creating it on demand keeps both requirements and moves the permission check to the moment of disclosure.

**Stop now**: one transaction sets the run to `stopped`, ends its override rows and cancels a pending bundle step (`pending → cancelled`); a step already running finishes. Allowed for users who can create bundles on the surface where the run lives; org surfaces load runs by `(uid, org_id)`.

**Alternatives considered**: in-memory timers for the delay (lost on restart, wrong in high availability); encrypting the token at rest for later display (contradicts FR-026).

**Note**: the stored payload can contain endpoint URLs with embedded credentials supplied by the publisher. API responses and the card show them redacted; the row is not readable through any other route.

## R16. Permissions and roles (FR-007, FR-008)

**Decision**: New actions `support.bundles:share` and `support.publishers:write`. `fixed:support.bundles:writer` gains `support.bundles:share`. New role `fixed:support.publishers:writer` with `support.publishers:write`. Grants with the toggle on: when `org_bundles_enabled = true`, all three roles go to org Admin and Grafana Admin; when it is false, only to Grafana Admin, or as `server_admin_only` dictates today. With the toggle off, registration is exactly today's.

Reading the publisher list needs `support.publishers:write` or `support.bundles:create` (the Recipes page needs it to explain trust). Applying and stopping a recipe needs `support.bundles:create`.

**Rationale**: Follows FR-007 literally. Editors and Viewers get nothing by default.

**Reading of FR-008 against FR-002**: FR-008 says that with org bundles off, org admins have no Support Center access; FR-002 says `server_admin_only` keeps deciding who may use the server admin page. When an operator has set both `org_bundles_enabled = false` and `server_admin_only = false`, the plan keeps today's meaning of the second setting: org admins have no org surface, and keep the instance page they have today. With the default `server_admin_only = true`, org admins have no access at all, which is FR-008 as written. To confirm with the spec owners.

## R17. Pages, navigation and frontend state

**Decision**: New feature folder `public/app/features/support-center` with an RTK Query API slice. Routes: `/admin/support` (org page; tabs Bundles, Recipes, Trusted publishers), `/admin/support/instance` (server admin page; tabs Bundles, Recipes), `/admin/support/bundles/:uid` (viewer), `/support/share` (public). Navigation entries are added by `navtreeimpl/admin.go` under Administration → General: "Support" for the org page when the requester has an org-surface permission, "Support (server)" under the same node for requesters with instance access, matching how "Settings" and "Organizations" are gated there. With the toggle on, the Help → "Support bundles" entry is hidden and `/support-bundles` and `/support-bundles/create` redirect to the page the user can access.

Frontend settings get a `supportCenter` block: enabled flags, endpoint limit, link lifetime, whether the instance encrypts bundles. Flags only drive what is shown; the server enforces all of them.

**Rationale**: AGENTS.md asks for RTK Query and function components for new code; the old folder uses thunks and is left as it is for the toggle-off path.

## R18. Rollout, logs, metrics, usage statistics (FR-043 to FR-045)

**Decision**:

- Toggle `supportCenter` in `featuremgmt/registry.go`: stage public preview, expression `false`, owner `identityAccessTeam` (code owner of the existing service), `RequiresRestart: true` because roles, routes and the log buffer are set up at start. Generated for Go and frontend.
- With the toggle off: no new route is registered (share addresses answer as any unknown path), no new role or action is declared, the log buffer is not installed, the runner and reconciler do not start. The new tables exist but are not used.
- Audit lines: logger `supportbundle.audit`, level info, one per event of FR-044, keys `event`, `bundleUid`, `orgId`, `userId`, `scope`, and `linkLabel` for share events. Labels are passed as values, never formatted into the message. No token, hash or URL is logged.
- Metrics, registered with `promauto.With(reg)` on the injected registerer: `grafana_support_bundle_build_duration_seconds` (histogram, label `scope`), `grafana_support_bundle_share_downloads_total` (counter, no labels).
- Usage statistics through the existing `getUsageStats`: bundles created per scope, selections per collector UID, links created, share downloads, recipes applied per publisher origin. Counters are kept in the `supportbundlestats` namespace of `kv_store` as today.

## R19. Defaults fixed at planning

The spec left these to planning ("Other assumptions"):

| Limit | Default | Setting |
|-------|---------|---------|
| Concurrent builds per org / per instance | 1 / 3 | `max_concurrent_builds_per_org`, `max_concurrent_builds` |
| Org bundle build time | 5 minutes | fixed |
| Recipe size / steps / bundle steps | 64 KB / 20 / 1 | fixed |
| Bundle step delay | 0 to 1,440 minutes | fixed |
| Share requests per client address | 30 per minute, burst 10 | `share_rate_limit_per_minute` |
| Share link label | 100 characters | fixed |
| Org publishers per org | 20 | fixed |
| Log line length in the buffer | 8 KB | fixed |
| Recorded request body | 16 KB | fixed |

## Unknowns

None remain open for the design. Items that need a person are listed in plan.md under "Open items".
