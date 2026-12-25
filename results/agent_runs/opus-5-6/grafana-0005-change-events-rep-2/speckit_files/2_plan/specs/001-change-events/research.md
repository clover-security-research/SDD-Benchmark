# Phase 0 Research: Change Events

Findings come from reading this checkout (HEAD `688b14290a6`). Claims about external providers and Alertmanager internals that could not be checked here are marked **verify** and must be confirmed during implementation. No `NEEDS CLARIFICATION` items remain.

## R1. Where the feature lives

- **Decision**: A new single-tenant service, `pkg/services/changeevents`, with REST routes under `/api`, SQL tables in the main database, and Wire DI. Domain types are kept free of HTTP and xorm concerns so a `ChangeSource` resource can wrap the service later.
- **Rationale**: The repository prefers app-platform resources and calls new SQL migrations "a last resort" (`contribute/backend/database.md`). This feature still needs them:
  - The delivery queue, deduplication, leases and deploy windows are high-volume operational state that needs unique constraints and conditional updates, not resources.
  - Disabling a source must be atomic with respect to event writes (FR-017). That needs source state and event rows in one transaction.
  - Delete must be reversible for 30 days with credentials intact (FR-053), while inline secure values are garbage-collected with their owner.
  - Annotations and Alertmanager silences, which this feature composes, are still consumed through legacy services.
- **Alternatives considered**:
  - *`apps/changeevents` with unified storage*: rejected for now. State would be split over two stores, so the re-check before each write could not be atomic.
  - *Hybrid (source as a resource, the rest in SQL)*: same problem, plus two secret systems.
  - *App plugin*: cannot write silences or own unauthenticated core routes.

## R2. Storing events

- **Decision**: Each event is an organization annotation written through `annotations.Repository`, plus one row in a `change_event` index table. The index is the authority for *whether* an annotation is a change event and for its source, kind, service, environment and test flag. The annotation is the authority for existence and for editable content.
- **Rationale**:
  - Anyone with annotation write permission can forge tags or `data`, so neither may identify an event.
  - Tag queries cannot express "service in S **or** (no service **and** the source covers S)" (FR-024).
  - `tag.ParseTagPairs` splits on every `:` and keeps only the second part, so `service:a:b` is stored as `service:a`. Filtering must not depend on tags.
- **Repository wiring**: `HTTPServer` wraps the repository with `annotationsapi.NewMigrationRepository`. The feature must use the same wrapper, or events would go to the wrong store when `[annotations.app_platform] api_migration_phase` is on. `item.Data` survives that proxy (`SetLegacyData`).
- **Update hazard**: `xormRepositoryImpl.update` assigns `existing.Tags = item.Tags` even when nil. Enrichment must read the annotation first and pass text and tags back.
- **Alternatives considered**: annotations only (cannot meet FR-024, forgeable); own table only (violates FR-025).

## R3. Reading events

- **Decision**: Filter and page in `change_event`, then load the matching annotations with `Repository.Find` (range = the page's min/max time, tag `change`) and intersect by annotation ID. If the result reaches the query limit, split the range and repeat. Rows with no annotation are omitted, and the page is refilled from the index.
- **Rationale**: One path works for both the SQL and app-platform stores, and deletions take effect at once. Loading by ID is expensive on the app-platform store (see the `GetByLegacyID` TODO).
- **Authorization**: The API checks `annotations:read` on `annotations:type:organization` for the caller explicitly. The route-level `annotations:read` check alone is not enough, because it also passes for users limited to dashboard annotations.
- **Alternatives considered**: SQL join (exact, but wrong when annotations live elsewhere).

## R4. Accepting deliveries quickly and durably

- **Decision**: The ingest handler authenticates, normalises, and inserts one `change_delivery` row plus one `change_delivery_task` per org in a single transaction, then returns `202`. Workers on every replica claim tasks with a lease. An in-process signal wakes local workers; a 1-second poll covers other replicas and retries.
- **Rationale**: `202` must survive a crash. Per-org tasks give "only the failed write is retried". SQL is the only shared store every Grafana install has.
- **Claiming**: conditional `UPDATE ... SET lease_owner, lease_until WHERE id = ? AND state = 'pending' AND lease_until < now`, checking affected rows. This behaves the same on SQLite, MySQL and PostgreSQL without `SKIP LOCKED`.
- **Retry**: exponential backoff from 1 s to 5 min, abandoned after 24 h with a diagnostic.
- **Alternatives considered**: in-memory channel (loses accepted work); NATS (optional component); `serverlock` around one worker (caps throughput at one replica).

## R5. Re-check before every write

- **Decision**: For the SQL annotation store, one transaction locks the source row (`SELECT ... FOR UPDATE`; SQLite serialises writers), re-checks source state, target state and block, then inserts the index row and the annotation. `Repository.Save` and `tag.Service` both join the session on `ctx`. Disable, delete, unlink and block update the same source row, so they wait for in-flight writes and win against later ones.
- **App-platform annotation store**: the write is remote and cannot join the transaction. The index row is reserved first with `annotation_id = 0`, state is re-checked, then the annotation is created and its ID recorded. On retry, the worker looks for an existing annotation whose `data.eventUid` matches before creating another. A request already in flight when a source is disabled can still land; this window is one HTTP call and is documented.
- **Rationale**: Meets FR-017 and FR-020 exactly in the default configuration.
- **Never hold this transaction** while calling a provider, the secrets service (its contract forbids encryption in transactions) or Alertmanager (it persists silences through its own connection, which would deadlock on SQLite).

## R6. Authenticating deliveries

- **Decision**: Order of checks: toggle (404) → body limit (413) → source exists (404) → source active (410) → detect format → format enabled (403) → credential (401) → allowance for valid deliveries (429) → content type and JSON (415/400) → map → enqueue (202).
- **Details**:
  - HMAC is computed over the exact bytes read; comparisons use `hmac.Equal` or `subtle.ConstantTimeCompare` on SHA-256 digests, so length is not leaked.
  - Both current and unexpired previous credentials are always evaluated.
  - An empty or missing stored credential refuses before comparing. An HMAC with an empty key must never validate.
  - Several values for a signature header are refused.
  - Source state and credentials are read from the database on every delivery, in one row, and never cached. This is why "immediately" holds on every replica. `SecretsKVStore` is unsuitable because it caches for seconds to minutes.
- **Format detection** needs to know whether the body has a top-level `app` object, so at most 1 MiB of JSON is scanned before authentication. The scan is streaming and stores nothing.

## R7. The Argo CD key must not leak through request telemetry

- **Decision**: The URL is `/api/change-events/ingest/{sourceUid}?key={ingestKey}`. A new middleware, registered **before** `RequestTracing` in `HTTPServer.addMiddlewaresAndStaticRoutes`, moves `key` from the query into the request context for this path prefix and rewrites both `r.URL.RawQuery` and `r.RequestURI`.
- **Rationale**: `RequestTracing` records `req.RequestURI` as a span attribute, and it is the first middleware after request metadata. `loggermw` logs `URL.Path` for every status other than 200/304, which includes 202, so a key in the path would be logged on every delivery. Scrubbing in the handler would be too late.
- The scrub runs regardless of the toggle. Matching handles `serve_from_sub_path` prefixes.
- Reverse proxies in front of Grafana may log the URL; the setup instructions say so (FR-015).
- **Alternatives considered**: key in the path (logged); HTTP basic auth or a header (the spec requires that the URL be sufficient).

## R8. Rate limiting

- **Decision**:
  - *Valid deliveries*: an in-process token bucket as a cheap guard, then a count of the source's `change_delivery` rows received in the last 60 s. The count makes the limit apply across replicas. Unsupported event types also insert a row (without a body) and so are counted.
  - *Failed authentication*: a separate in-process limiter keyed by source and client address. When exhausted, failures get `429` instead of `401`. **It never short-circuits a delivery before its credential is checked.**
- **Rationale**: Behind a reverse proxy all callers may share one address. Rejecting early on the failure limiter would let an attacker block real deliveries, which FR-018 forbids. Verification is at most one HMAC over 1 MiB.
- `pkg/registry/apis/provisioning/webhooks/ratelimit.go` is the pattern for a bounded, evicting limiter.

## R9. Credential storage

- **Decision**: One `secure_json_data` column on `change_source`, encrypted with `secrets.Service.EncryptJsonData`, holding the signing secret, Argo CD key, their previous values and per-connection tokens. Register `jsonSecret{tableName: "change_source"}` in `pkg/services/secrets/migrator/migrator.go` so key rotation re-encrypts it. That migrator requires `id`, `secure_json_data` and `updated` columns.
- **Rationale**: Same mechanism as data sources and plugin settings. Credentials are read, updated and destroyed atomically with the source row.
- Secrets are 32 random bytes from `crypto/rand`, encoded base64url, with prefixes `gcs_` (signing) and `gck_` (Argo CD) so secret scanners can detect them. The source UID is also random and is not a credential.
- API responses use distinct types: `ChangeSource` has only `...Set` booleans, and `ChangeSourceCredentials` is returned only by create, enable-Argo CD and rotate.

## R10. Permissions across orgs

- **Decision**: New actions `changesources:read` and `changesources:write`, unscoped within an org. Checking another org mirrors `AuthorizeInOrgMiddleware`: `authn.Service.ResolveIdentity(ctx, orgID, requester.GetID())`, with the same global-org fallback, then `AccessControl.Evaluate`. It runs in the service layer, so every interface gets it. File provisioning calls a separate, explicitly named service method.
- **Which orgs are checked** when saving:
  - targets being added: always;
  - every remaining target: if quiet mode is turned on, the window is lengthened, or default labels change;
  - removals: owning org only.
- Identities that cannot be resolved in another org, such as service accounts, are refused. Terraform with a service account therefore cannot set targets; it can with a user's credentials. This is documented.
- The saved list is re-read under the source row lock, so two concurrent edits cannot bypass the comparison. Updates carry a `version`.

## R11. Background identity

- **Decision**: A `StaticRequester` built per org with only `annotations:read|create|write` on organization annotations, and `alert.instances:read|create|write` for silences. `identity.WithServiceIdentity` is not used, because it is Grafana Admin with broad permissions (FR-052).
- `annotations.Repository` performs no write authorization, so org confinement comes from R5. Silences go through `notifier.SilenceService`, which does authorize and applies silence limits.

## R12. Silences

- **Decision**: Desired state lives in `change_deploy_window`; a reconciler makes Alertmanager match it. Event processing only edits the row, then signals the reconciler. Create, extend and end are idempotent.
- **Details**:
  - `AlertNG` exposes a `SilenceService` accessor built the same way as in `api.go`. When unified alerting is disabled, windows are not opened and a diagnostic says why.
  - *Crash between create and recording the ID*: before creating, list silences and look for this window's event link in the comment with `createdBy = change-source:<uid>`.
  - *Extension*: upsert with the same ID, matchers and start time. **Verify** in an integration test that the ID stays stable; the returned ID is always stored.
  - *Manual end*: on a repeated start, if the silence is expired in Alertmanager before the end time we set, the window becomes `ended_manually`. A silence that cannot be found after 30 s of retries is treated the same way, because the safe outcome is that alerts notify.
  - *HA*: another replica may not have the silence yet, so "not found" while ending is retried until the window's own end time.
  - Matchers are equality matchers for all event labels. If Alertmanager rejects a label name, no silence is created and a diagnostic is stored. Labels are never dropped to make a silence valid, because that would widen it.
- **Ordering**: a window row is also created by a finish that arrives first, so a late start with an event time at or before the finish opens nothing.
- **Alternatives considered**: calling Alertmanager directly from event processing (orphans silences on crash); mute timings (not label-specific per deployment).

## R13. Enrichment and outbound safety

- **Decision**: A dedicated client in `changeevents/enrichment` with its own `http.Transport`:
  - `net.Dialer.Control` inspects the resolved IP actually being connected to, after unmapping IPv4-in-IPv6. Denied: loopback, link-local, unspecified, multicast, and known metadata addresses outside link-local (`fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`).
  - Admin deny and exempt lists accept CIDRs and host names. A deny entry wins over an exempt entry; an exempt entry overrides only the built-in list.
  - Environment proxies are ignored, because the check would then see only the proxy's address. Documented as a limitation.
  - `CheckRedirect` allows at most 3 redirects and only to the same scheme, host and port.
  - 10 s timeout per request, 5 MiB response cap.
- Private (RFC 1918) ranges are allowed, since self-managed GitLab and GitHub Enterprise usually live there. Admins can deny them.
- **URL building**: scheme, host and port come from the stored connection. Owner, repository and SHA come from the delivery, must match strict patterns (no `.`/`..` segments), and are path-escaped. `github.com` maps to the constant `api.github.com`; GitHub Enterprise uses `/api/v3`; GitLab uses `/api/v4`.
- **Provider errors**: 2 KB maximum, valid UTF-8, with the token and its encodings redacted before storage.
- **Cache**: a table keyed by source, connection, connection generation, repository and SHA. Changing or removing a token increments the generation, so an in-flight request with the old token cannot repopulate it.
- Enrichment runs once per delivery and the result is copied to each org's event. The source is re-checked before each provider call and each update.

## R14. Showing untrusted text

- **Decision**: `annotation.text` is stored HTML-escaped. The raw values are in `annotation.data` and are rendered as React text by the new components. URLs are validated as absolute `http`/`https` on write **and** again in the frontend.
- **Rationale**: Existing annotation surfaces render `text` as sanitised HTML (`AnnotationTooltipBody`, `RenderUserContentAsHTML` in the annotations list panel). Sanitising still allows links and formatting, so a commit title could inject a link. Escaping at write also covers third-party panels.
- **Consequence**: raw API consumers see entities such as `&lt;` in `text`; the documentation points them at `data`.
- The text is the one-line summary from Story 3 and is rewritten after enrichment, unless a user has edited it. The last text written is kept in the index row for that comparison.

## R15. Public dashboards and snapshots

- **Decision**: `PublicDashboardServiceImpl.FindAnnotations` runs queries as a service identity, so a tags annotation on `change` would expose events today. After each `Find`, IDs present in `change_event` for that org are removed. Lookup failure fails the request. The new Changes query type is skipped outright.
- The filter ignores the toggle: events stay stored after the feature is turned off.
- It depends only on a small read-only store interface, avoiding a Wire cycle.
- Public pages do not render the drawer. Dashboard snapshots omit the Changes layer, because they can be opened without annotation permission.
- **Known effect**: filtering after `Limit` can return fewer annotations than the limit.

## R16. Changes annotation and linked dashboards

- **Decision**: A new Grafana data source annotation query type, `changes`, that calls the timeline API. It persists through the existing v1 and v2 annotation models without a schema change.
  - *New dashboards*: while a dashboard is unsaved, adding a variable named `service` adds the layer once. Removing it sticks.
  - *Linked dashboards and folders*: links are stored with the source and resolved at load time, producing an unsaved layer when the dashboard has no Changes query of its own. A saved query, enabled or disabled, always wins. In a linked dashboard "remove" saves a disabled query.
- **Rationale**: Rewriting saved dashboards would fail for provisioned and Git-managed ones, create versions nobody asked for, and miss dashboards added to a folder later.
- Link permission is checked on added links only: `dashboards:write` for the dashboard or `folders:write` for the folder, in the owning org.

## R17. Explore

- **Decision**: Add a **Changes** toolbar button that opens the shared drawer, a graph toggle that is off by default, and an "Annotations" query type in the Grafana data source editor for Explore.
- **Rationale**: That editor offers only random walk, live measurements and file listing, so tag search is not reachable from Explore today. `getAnnotations` also expects a nested `target`, so Explore queries need a small adapter.

## R18. Raw deliveries and retention

- **Decision**: Body and diagnostics are stored on `change_delivery`, in the owning org only, with no headers. Only the normalised event type is kept for **Copy as curl**.
- **Removal**:
  - at 30 days, or at `[annotations.api] max_age` if shorter, by a sweep that runs *before* the annotation cleaner;
  - directly after that cleaner for count-based retention;
  - in the same request when an event annotation is deleted through `/api/annotations`;
  - within 10 minutes when it is deleted through another route. The delivery endpoint returns 404 as soon as the owning-org annotation is gone.
- The row without its body is kept 30 days for deduplication.
- Bodies use `MEDIUMBLOB`; MySQL `BLOB` and `TEXT` stop at 64 KB. Event `data` is capped at 60 KB for the same reason, dropping commits from the end and marking the list as truncated.

## R19. Deduplication keys

- **Decision**: SHA-256 of format plus: GitHub `X-GitHub-Delivery`; GitLab `Idempotency-Key`, else `X-Gitlab-Event-UUID` plus the body hash; Generic, the signature value; Argo CD, the template's `id` field, else the body hash. Unique per source. A duplicate returns `202` with the original event ID.
- **Rationale**: GitLab reuses the event UUID across related hooks (**verify** against GitLab documentation), so it is not enough alone.
- GitHub and GitLab identifiers are not covered by a signature. Someone who has captured a signed GitHub request can replay it with a new ID; the scheme offers no timestamp to prevent this.

## R20. Copy as curl

- **Decision**: Generated by the server. The body is base64 in a quoted heredoc, decoded by `openssl`, and piped to `curl --data-binary @-`. Credentials are environment variables with placeholder values, signatures are computed when the command runs, and a new delivery ID is generated so the re-send is not discarded as a duplicate.
- **Rationale**: Base64 contains no shell metacharacters. A command-line argument would exceed Linux's per-argument limit for large bodies.

## R21. Feature toggle

- **Decision**: `changeEvents`, `FeatureStagePublicPreview`, `Expression: "false"`, `Generate{LegacyGo, LegacyFrontend, React}`. Read through OpenFeature at run time in both backend and frontend.
- **Rationale**: New flags should be named `component.feature`, but the PRD, spec and admin documentation fix this name. The generator test accepts unprefixed names when a legacy target is set.
- Routes are always registered. A middleware returns `404` when the toggle is off, and workers skip their loop.

## R22. Audit, metrics, analytics

- **Audit**: an `AuditRecorder` interface with a no-op OSS binding, called by the service for each action in FR-061. Enterprise supplies the implementation; no usable hook for legacy routes was found in this repository. Records contain names of changed fields, never credential values.
- **Metrics**: full names with the `grafana_` prefix, registered once through the injected `prometheus.Registerer` per `contribute/backend/instrumentation.md`.
- **Usage stats**: `usagestats.Service.RegisterMetricsFunc` reports sources per org by type.
- **Dashboard share**: the frontend adds a `has_changes_annotation` property to the existing dashboard-loaded interaction. Counting saved queries in the backend would mean parsing every dashboard.
- **Drawer opens**: a feature event in `public/app/features/change-events/analytics/main.ts`, following existing `analytics/main.ts` files.

## R23. Migration and rollout

- All migrations are additive and not gated by the toggle, as `database.md` requires. The golden file `testdata/migration_ids.txt` is regenerated.
- Backend ships first in its own PRs, frontend after. The frontend treats `404` from the API as "feature absent".
