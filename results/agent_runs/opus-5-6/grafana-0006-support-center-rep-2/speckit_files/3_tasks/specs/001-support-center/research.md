# Research: Support Center

Phase 0 output for [plan.md](./plan.md). Each entry resolves an unknown or a technology choice. Statements about current behaviour were checked in this checkout (Grafana 13.4.0-pre, commit `688b14290a6`) or in `grafana-plugin-sdk-go` v0.300.0, the version pinned in `go.mod`.

## Summary of findings that shape the design

| Finding | Where | Consequence |
|---|---|---|
| `kvstore` writes complete values to the log at debug level, and reads every value in a namespace to list it | `pkg/infra/kvstore/sql.go` | R1: new bundles are not stored in `kvstore`. R8: values are removed from those log lines |
| Bundle handlers check only the permission, never ownership | `supportbundlesimpl/api.go` | R2 |
| The existing HTTP capture sits outside the authentication middlewares, reads whole bodies, masks nothing, and only acts on queries | `clientmiddleware/http_capture_middleware.go`, `harcapture` | R4: a separate recorder |
| Plugins in separate processes record traffic for `QueryData` only, not `CheckHealth` | SDK `backend/har_capture_middleware.go` | R4: summary only for these plugins in this version |
| `FromContext` loggers carry the trace ID but not the org; only `ReqContext.Logger` has `orgId` | `contexthandler.go`, `pkg/infra/log/log.go` | R7: org attribution is new work |
| The URL is recorded by request tracing, the request log, the gzip error log and the render-auth error | `pkg/middleware`, `loggermw`, `authn/clients/render.go` | R11 |
| Google Tag Manager is embedded in the HTML, before any React code runs | `public/views/index.html` | R11: suppression has to start on the server |
| No `kvstore`-backed poller copies log levels between replicas | searched `pkg/` | R9 |
| `encoding/json/jsontext` canonicalises per RFC 8785 and rejects duplicate names; the repo already uses it | Go 1.27.4, `pkg/plugins/backendplugin/chunked/accumulator.go` | R10: no new dependency |

---

## R1. Where bundles are stored

**Decision**: Use new SQL tables (`support_bundle`, `support_bundle_chunk`) for bundles created with the toggle on. Archives are split into 2 MiB rows. Bundles in the existing `kvstore` namespace stay readable through a legacy adapter until they expire. With the toggle off, the current store and code path are used unchanged.

**Rationale**:

- `kvStoreSQL.Get` and `Set` log the full value at debug level. A recipe that raises `infra.kvstore.sql` would copy whole archives into the server log, and from there into the next bundle.
- `List` loads every archive to return the metadata. The page polls once a second while a bundle is pending; 20 bundles per org would make that very expensive.
- FR-014 (1 building, 20 stored) must hold across replicas. `kvstore` has no conditional write or suitable unique index.
- Small chunks stay below every supported database's packet limit and let downloads stream, which matters for bundles above 25 MB (SC-007).

**Alternatives considered**:

- *Keep the `supportbundle` namespace with extra fields*, as the PRD suggests. Rejected for the reasons above. The spec marks this as non-binding design input.
- *Metadata in `kvstore`, archive in a table*. Rejected: quotas and state changes would still need cross-replica locking, with two stores to keep consistent.
- *Object or file storage*. Rejected: not available on every install (FR-068).

**Transition**: Legacy bundles have no org or scope and are treated as instance-wide (FR-064). Whether one is encrypted is read from its first bytes (gzip or age header), not from the current setting. Creating a link to a legacy bundle first moves it into the new tables under the same identifier, in one transaction, because retention and link limits live there. Bundles created with the toggle on are hidden while it is off, and cleanup still removes them.

## R2. Access decisions

**Decision**: Keep route-level permission checks and add one function in the service, `authorizeBundle(ctx, requester, bundle, action)`, that every by-identifier operation must use. Store methods for org callers also take the org ID in the `WHERE` clause.

- *Instance access* = `GetIsGrafanaAdmin()`, or `server_admin_only = false` and the caller holds the relevant permission.
- *Org access* = the item is org-scoped, its org equals the requester's current org, `org_bundles_enabled` is on, and the caller holds the permission.
- Reaching an org-scoped item in another org requires being a server admin. The wider instance access does not grant it (FR-002).
- A failed check returns the same error value as a missing row, so status, body and code path match.

**Rationale**: Permissions such as `support.bundles:read` have no scope, so holding one in org A says nothing about org B. A single function makes the rule testable as a table.

**Alternatives considered**: *RBAC scopes per bundle* (`support.bundles:uid:x`): rejected, since it needs managed permissions for 72-hour objects and changes the published permission contract.

## R3. The toggle and role grants

**Decision**: Register `supportCenter` with `Generate{LegacyGo: true, React: true}`. The feature is active only when the toggle was on at startup **and** is on at evaluation time.

- Fixed roles are declared once at startup, so grants and the log buffer follow the startup value. Turning the feature on needs a restart.
- Turning it off at runtime takes effect at once, including for links (FR-044). Org admins still hold their grants until restart, so in that state the original handlers additionally require instance access.
- With the toggle off at startup, role definitions and grants are exactly today's.
- With `org_bundles_enabled` on, reader, writer and publisher-writer roles are granted to `Admin` and Grafana Admin. With it off, grants follow `server_admin_only` as today.

**Rationale**: `contribute/feature-toggles.md` asks for runtime evaluation, but grants are static. Combining both fails closed.

**Naming**: Repository convention for new flags is `component.flagName`. FR-063 fixes `supportCenter`, so a legacy target is used, which the naming test permits. This is recorded in the plan's Complexity Tracking.

## R4. Recording data source health checks

**Decision**: Add a recorder in `pkg/infra/httpclient/exchangerecorder`, activated by a value in the request context, and install its middleware as the **last** entry in `httpclientprovider.NewForConfig`, after SigV4. Run checks through `plugins.Client.CheckHealth` with a plugin context from `plugincontext.Provider.GetWithDataSource`, after the same `DataSourceRequestValidator` check the API makes.

- **Position**: the SDK's contextual middleware runs before basic auth, custom headers and SigV4. Recording there would show a request with no credentials, and support could not tell a missing credential from a masked one (FR-019). The last position sees the request as sent.
- **Isolation**: the recorder exists only in the check's context, so concurrent queries on the same cached client are not recorded (FR-017).
- **Bodies**: captured with a tee as the plugin or transport reads them, never with `ReadAll`. This keeps streaming behaviour and bounds memory. An entry is finalised when the body closes or the check ends.
- **Network facts**: `httptrace` supplies the DNS result, connected IP and reuse; `Response.TLS` supplies the certificate chain. On a reused connection no DNS event occurs, so the summary uses a separate lookup and says so. Through a proxy, the connected IP is the proxy's and is reported as such.
- **Limit**: 500 exchanges per check as a memory guard. Reaching it is stated in the recording and summary.
- **Format**: HAR 1.2 with the `chromedp/cdproto/har` types already in use.

**Plugins in separate processes**: SDK v0.300.0 captures `QueryData` only and `CheckHealthResult` has no field for a recording. These data sources get a summary: health result, a DNS lookup of the configured URL, latency, and the reason `plugin_process_not_recordable`. Adding it needs an SDK release and is outside this repository. If it arrives, its output must pass through R6.

**Data sources that forward user identity**: `oauthPassThru`, a non-empty `keepCookies`, or Azure `currentuser` authentication are reported as `requires_user_identity` and not run.

**Not borrowing credentials**: the check runs in a fresh context without `ReqContext`, so the OAuth, cookie and user-header middlewares do nothing. The ID-forwarding middleware falls back to the requester in the context, so the requester passed is a copy with an empty ID token.

**Which data sources**: those in the bundle's org for which the creator passes `datasources:query` on that UID **and** the `DatasourceGuardian` query filter. The OSS guardian allows everything, so it is not sufficient alone.

**Alternatives considered**:

- *Extend `harcapture`*. Rejected: its documented behaviour is unmasked, whole-body capture for a different feature, and its position is wrong for this purpose.
- *A dedicated proxy for plugin traffic*. Rejected: needs TLS interception.

## R5. Endpoint checks and blocked destinations

**Decision**: A dedicated client in `supportbundles/connectivity`, not the data source client. Redirects are followed by our own loop, up to 10.

**Every hop is evaluated in this order**:

1. Scheme is `http` or `https`; no user information in the URL. A submitted URL containing any is rejected with 400. User information in a redirect target is dropped.
2. Deny list, by host and by address. A match blocks.
3. `data_source_proxy_whitelist`, when set: `host:port` must match exactly, as in `ds_proxy.go`.
4. Allow list. A match skips step 5 only.
5. Built-in blocked ranges.

**Enforcement on the connected address**: direct connections use a `net.Dialer` with `ControlContext`, which sees the resolved IP immediately before connecting. This covers DNS rebinding, redirects and unusual address spellings.

**Proxies**: `http.ProxyFromEnvironment` is evaluated per hop. Two transports are used, so the exemption for the proxy's own address cannot apply to a destination: one direct and guarded with no proxy, one that can dial only the chosen proxy. Before a proxied request, the destination is resolved locally and every address is checked. **If it cannot be resolved locally, the check is refused** with a reason telling the operator to allow that host; otherwise a name known only to the proxy could lead to a metadata service. The proxy still does its own lookup, so a name that changes between the two lookups remains a residual risk, recorded for the documentation.

**Built-in blocked ranges**: loopback, link-local, unspecified (including `0.0.0.0/8`), multicast, broadcast. IPv4 addresses embedded in IPv6 (mapped, compatible, NAT64, 6to4) are unwrapped first. Metadata addresses outside link-local are listed explicitly: `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`. Hosts written as legacy numeric IPv4 (`2130706433`, `0x7f.1`) are normalised before checking.

**Settings names** (left to planning by the spec): `connectivity_allowed_destinations` and `connectivity_denied_destinations`. Space- or comma-separated entries: IP, CIDR, `host`, `host:port`, or `*.suffix`.

**No credential carry-over**: each hop is a new `GET` with only `User-Agent` and `Accept`; no cookie jar, no `Referer`, nothing copied from the previous hop. The instance's proxy credentials go to the proxy only.

**Reporting**: a blocked destination gives status `blocked` and nothing else: no address, DNS result or matching rule.

**Time**: 15 s per endpoint including redirects, 15 s per data source, 10 checks at a time, 60 s for the collector. Unfinished checks are `not_completed`.

**Alternatives considered**: *Validate the URL once before sending*: rejected, defeated by redirects and rebinding. *Reuse `validations.DataSourceRequestURLValidator`*: does nothing in OSS; still called in addition, so Enterprise rules apply.

## R6. Masking

**Decision**: One package, `supportbundles/redact`, applied by the bundle builder to every file between collection and archiving. Collectors cannot bypass it. A masking error or panic drops the file and records the omission in `manifest.json`.

**Layer 1, all files**:

- JSON is walked. A value whose key contains `password`, `secret`, `token` or `key` (case-insensitive) becomes `*********`; scalars nested under such a key are masked too.
- `setting.RedactedValue` still applies, so everything masked today stays masked (certificates, provider configuration, licence, URL passwords).
- Text and logs: logfmt and JSON lines are parsed for key-value pairs; `Authorization`-style values and credentials in URLs are matched by pattern.

**Layer 2, recordings, applied before layer 1**:

- Headers use an allow list of names known to be safe. Every other header value is masked, with name and position kept.
- URL user information, plus query parameters not on a small safe list, are masked in request URLs, `Location` and `Referer`.
- JSON and form bodies are masked by field name. Values found in token response fields (`access_token`, `id_token`, `refresh_token`) are added to the known secrets for the whole recording.
- Known secrets are the data source's decrypted values, basic auth password, custom header values, and the proxy credentials. They are replaced wherever they appear: raw, URL-encoded, base64 (standard and URL, padded or not), hex, JSON-escaped and HTML-escaped, `user:password` pairs in base64, and individual lines of multi-line keys. Error messages and health messages go through the same step.

**Order for bodies**: decode, mask, then cut to 64 KB. Cutting first could split a secret so that it no longer matches. The recorder therefore keeps 64 KB plus the longest known secret form. Because cut JSON is not valid JSON, field masking uses a tolerant token scan that masks an unterminated value to the end. Gzip and deflate bodies are decoded with an output limit. Bodies in another encoding, or binary, are omitted with a marker, since they cannot be searched.

**Very short secrets** (under 4 characters) are replaced only where they are a whole value; replacing every occurrence would destroy the file.

**Consequence to accept**: "contains `key`" is broad. Some harmless values, such as usage statistics with `key` in their name, will be masked. FR-030 requires it, and FR-009 allows masking to change output.

**Alternatives considered**: *Deny list of sensitive headers*: rejected by FR-018. *Masking inside each collector*: rejected, since extensions would not be covered.

## R7. Server log excerpt and org attribution

**Decision**: Add an in-memory buffer to `pkg/infra/log`, fed from `compositeLogger`, and a private attribution value carried by the context.

- `log.WithOrgAttribution(ctx, orgID)` stores the org. A built-in contextual provider adds a key of an unexported type to `FromContext` loggers. `compositeLogger` removes that pair before calling the console, file and syslog handlers, so existing log output does not change.
- It is set in `contexthandler` (request context and `ReqContext.Logger`) once the user is known, and in `ngalert`'s `models.WithRuleKey`, so rule evaluation is attributed.
- Ordinary `orgId` or `org_id` fields are **not** used. They often name the org being acted on, not the one acting, and FR-028 requires attribution from context.
- Two different attributions on one line mean the line has no org.
- Each line is formatted and copied when written, cut at 16 KiB, and held in a ring of `server_log_lines` entries with a 32 MiB total limit. A line is kept if at least one configured handler would have accepted it, which is "the level in effect" including temporary changes.
- The buffer is created only when the feature is active.
- An org-scoped bundle on an instance with more than one org gets only its own lines. The number of orgs is read when the bundle is built.

**Known limits, stated in the file header**: lines from loggers not created with `FromContext`, from plugins in separate processes, and from startup carry no org and are left out of org-scoped excerpts on multi-org instances.

**Alternatives considered**: *Read the log file*: rejected; console-only installs have none and it cannot be attributed. *Match on `orgId=`*: rejected by FR-028. *A buffer per org*: rejected; memory would grow with the number of orgs.

## R8. Temporary log levels in the process

**Decision**: Add `log.SetLevelOverrides(map[string]Level)` to `pkg/infra/log`. The manager keeps configured levels as ordered values and rebuilds the affected named loggers with, for each handler, the more detailed of the configured and temporary level. `New` and `initialize` use the same function, so loggers registered later also follow it.

**Rationale**: `logManager` already swaps loggers atomically through `SwapLogger`, and contextual children refer to the parent's swap logger, so they follow at once. Today's `level.Option` values are functions and cannot be compared, hence the refactor. "More detailed wins" makes it impossible to make a logger quieter (FR-051).

**Related fix**: `pkg/infra/kvstore/sql.go` stops logging values at debug level and logs their length. Otherwise a recipe could copy stored values into a log that org admins can read.

**Limits**: a plugin in a separate process decides which lines it emits; the override affects only what Grafana accepts from it. Loggers from the app SDK's default logger are not named individually and are unaffected.

## R9. Keeping replicas in step

**Decision**: The database is the only channel. Every replica polls active log-level steps every 10 s (with jitter) and applies the complete set. Each also sets a local timer for every end time.

- **Start and stop** reach all replicas within about 15 s, inside the 60 s limit.
- **Ending without communication**: the local timer ends the change even if the database is unreachable.
- **Restart**: steps found in a replica's first poll that started before the process did are ignored for its lifetime, so it returns at configured levels.
- **Clocks**: end times are absolute, so replicas need clocks within a few seconds, as session handling already assumes.
- **Audit lines**: the replica whose conditional `active → ended` update succeeds writes the single "ended" line.

**Alternatives considered**: *`kvstore` poller*: the PRD assumed one, and none was found. *Grafana Live or NATS*: need Redis or NATS, ruled out by FR-068. *`serverlock`*: elects one replica, but every replica must act here.

**Limits across replicas** use unique indexes on nullable columns rather than locks. A numbered slot is set while an item counts towards the limit and `NULL` afterwards. SQLite, MySQL and PostgreSQL all allow many `NULL`s in a unique index. An insert that conflicts retries the next free slot, then reports the limit. This covers builds and stored bundles per org, active links per bundle, and one run of a recipe per org.

**Delayed bundle steps**: a scheduler on every replica polls due steps every 10 s. In one transaction it changes the step from `pending` to `running` with a conditional update and inserts the bundle row under an identifier chosen at apply time. Only one replica can succeed, and the unique identifier is a second guard.

**Interrupted builds**: the builder updates `heartbeat_at` every 15 s. Any replica marks a pending bundle failed when the heartbeat is over 2 minutes old. Completion is conditional on `state = 'pending'` and the same builder, so a late builder cannot revive it.

## R10. Recipe verification

**Decision**: Use the standard library: `crypto/ed25519`, `encoding/json/jsontext` and `encoding/json/v2`.

1. Limit the document to 64 KiB. Decode with duplicate names and unknown members rejected, at the top level and per step type.
2. Canonicalise the received `recipe` value with `jsontext.Value.Canonicalize` and verify the signature over those bytes against the **full** key.
3. Check expiry, limits, publisher rules and permissions.

`/apply` runs the same function on the submitted document. Nothing is carried over from `/verify`. The document is sent as a string, so the bytes checked are those pasted.

**Key identifier**: first 16 hexadecimal characters of SHA-256 over the raw 32-byte public key. It only finds candidates; every candidate with that identifier is tried.

**Key format**: base64 of the 32 raw bytes, or a PEM `PUBLIC KEY` block, normalised to raw bytes. `recipe_publisher_keys` holds comma-separated `Display Name:base64key` entries, since names can contain spaces. A malformed entry stops startup with a clear message.

**Built-in key**: Grafana Labs Support has not supplied it yet. The built-in list is empty until it does. A test key must never be compiled in; tests inject their own.

**Checked**: a small program confirmed `Canonicalize` sorts and normalises as required and reports `duplicate object member name`.

**Alternatives considered**: `gowebpki/jcs`: a new dependency for something the toolchain provides.

## R11. Keeping link tokens out of telemetry

**Decision**: Remove the token at each place that records URLs, and load no telemetry on the share page.

**Server**: a helper, `middleware.SafeRequestPath` / `SafeRequestURI`, replaces whatever follows `/support/shared/` with `[redacted]`. It decides on the decoded path, so encoded variants are covered. It is used in:

- `request_tracing.go`, for `http.url` and `url.path`. These are set before routing, so route names are not available;
- `loggermw`, for `path` and `referer`;
- `gziper.go`, for its two write-failure messages;
- `authn/clients/render.go`, which puts the URL in an error.

Request metrics use the route pattern, not the path, and need no change. Handlers never put the token in errors. Only the hash reaches the database, so query logging is safe.

**Response headers** on the page and API: `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`. The same page headers are added in `pkg/services/frontend` for installs using the frontend service.

**Browser**: on `/support/shared/*` the server renders the page without the Google Tag Manager block, `initEchoSrv` registers no backends (Faro, GA, GA4, Rudderstack, Application Insights, PostHog, console), and app plugins are not preloaded, because third-party code could read the address. The page is chromeless with no in-app navigation, so a full load is the only way in or out.

**Alternatives considered**: *Token in the URL fragment*: safer, but the route is fixed by the PRD. *Filter URLs in each telemetry backend*: rejected; several collect the address themselves, and one missed backend leaks the token. *Remove the token from the address bar after loading*: rejected; reloading would break the page.

**Outside our control**: access logs of reverse proxies in front of Grafana. This goes in the documentation.

## R12. Share link service

**Decision**:

- Token: 32 bytes from `crypto/rand`, base64url without padding. SHA-256 is stored with a unique index.
- Every request checks everything again: settings and toggle, not revoked, not expired, bundle complete and unencrypted. There is no cache, so revoking works from the next request on every replica.
- Any failure returns one fixed 404 response. The page itself always returns the same HTML; only the API validates the token.
- Rate limits per replica, before the database: a token bucket per address in a bounded LRU (5/s, burst 20), then one for all share requests (50/s, burst 100), and 4 concurrent archive operations. Client addresses come from headers a caller can forge, so the shared limit is the real protection.
- The visitor's own session, if any, gives no extra rights on share routes and is not used in responses.

**Races**: creating a link updates the bundle row in the same transaction, and cleanup deletes the bundle only `WHERE NOT EXISTS` an active link. The database orders the two.

## R13. Viewing files

**Decision**: Read the requested file from the stored archive as a stream. File names are matched against the archive's index and never used as file system paths. Every file is returned as `text/plain; charset=utf-8` with `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox; default-src 'none'` and `Content-Disposition: inline`. The browser code turns text into tables and lists, with all values rendered as React text.

**Route**: file paths contain slashes, so `files[/:path]` is registered as `/files` and `/files/*`.

**Copy as cURL** is built in the browser by one pure function:

- POSIX single quotes; `$'…'` with escapes when a value has control characters, including line breaks and the escape sequence that ends a bracketed paste;
- `--url`, `--data-raw`, `--globoff` and `--proto '=http,https'`, so no value is read as an option, file name or URL pattern;
- header names and methods must match the HTTP token grammar, otherwise they are left out with a note. `-H @file` would make curl read a file;
- if the recorded body was cut or omitted, the interface says the command is incomplete.

It targets POSIX shells, which the interface states.

## R14. Interface structure

**Decision**: New code goes in `public/app/features/support-bundles` as function components with RTK Query, `useStyles2` and `@grafana/ui`. The existing Redux pages stay untouched for the toggle-off path and are deleted at GA. Route components choose between old and new using the generated `useFlagSupportCenter` hook.

**Addresses**:

| Page | Address |
|---|---|
| Administration → Support | `/admin/support` (tabs `/recipes`, `/publishers`) |
| Server admin → Support | `/admin/server/support` (tabs `/recipes`, `/log-levels`) |
| Bundle viewer | `/admin/support/bundles/:uid`, `/admin/server/support/bundles/:uid` |
| Share page | `/support/shared/:token` |
| Old address | `/support-bundles` and `/support-bundles/create` go to the server page, or to the org page for users without instance access |

**Navigation**: the current menu has no "Server admin" section. One is added under Administration (`cfg/server`), in both the Go tree (`navtreeimpl/admin.go`) and the client tree (`core/navtree/sections/admin.navEntry.ts`), which must match. The Help menu entry is shown only with the toggle off.

## R15. Usage statistics, metrics and audit lines

**Decision**:

- `grafana_support_bundle_duration_seconds` (histogram, label `scope`) and `grafana_support_share_downloads_total` (counter), with full names in the `Name` field and the injected `prometheus.Registerer`, per `contribute/backend/instrumentation.md`.
- Cumulative usage counts extend the existing `supportbundlestats` namespace. They are best effort, as the current counter is.
- Audit lines use one helper with a fixed set of events and fields. Values are always passed as key-value pairs, never formatted into the message; labels and names are limited in length and refused if they contain control characters.

## R16. Org deletion and identity for background work

**Decision**: Register one `orgdelete.Renderer` per new table through `orgdelete.Registrar`. Every new table therefore has an `org_id` column, including links and archive chunks. A bundle build in progress in a deleted org finds no row to complete and discards its result.

Delayed steps resolve the person again with `authn.Service.ResolveIdentity(ctx, orgID, typedID)`, then check that the account is active, belongs to the org, and still holds the permissions. Any failure cancels the step with a reason. Runs started from the server page require instance access at that moment.

## Open items that need people, not research

| Item | Owner | Effect until resolved |
|---|---|---|
| Grafana Labs Support public key | Grafana Labs Support | Only operator-added and org-added publishers work |
| `CheckHealth` recording in the plugin SDK | Plugin SDK maintainers | No recording for plugins in separate processes |
| Confirmation of the spec's nine departures from the PRD | Product and engineering leads | The plan follows the spec |
