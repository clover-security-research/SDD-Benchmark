# Phase 0 Research: Change Events

All findings were checked against this checkout (`688b14290a6`, version `13.4.0-pre`). Nobody was available for clarification, so each open choice was decided here. Items that need a human decision are collected under [Needs confirmation](#needs-confirmation).

## R1. Where the feature lives

- **Decision**: A new service, `pkg/services/changeevents/`, wired in `pkg/server/wire_core.go`, run as a background service, with its own routes registered through `routing.RouteRegister` (the pattern in `pkg/services/correlations`).
- **Rationale**: The specified URLs are legacy `/api/...` paths, and the feature joins several legacy services: annotations, silences, secrets, org and access control.
- **Alternatives considered**: An App Platform app under `apps/` (see R2). Extending `pkg/services/annotations` was rejected because it would pull webhooks, credentials and alerting into a widely imported package.

## R2. Storage

- **Decision**: New tables in the main SQL database, plus one row per event and org in the existing `annotation` table. See [data-model.md](data-model.md).
- **Rationale**: `pkg/services/sqlstore/migrations/migrations.go` calls a new migration "a last resort", so alternatives were weighed first. The feature needs guarantees that a schema-free option does not give:
  - accepting a delivery durably before replying `202` (FR-015);
  - rejecting duplicates through a unique constraint, across instances (FR-019);
  - one transaction that checks "is the source still active?" and writes to several orgs (FR-046, SC-004);
  - time-range queries joined to annotations (FR-027).
- **Alternatives considered**:
  - *Unified storage / App Platform*: no transaction across resources or namespaces, and no uniqueness beyond the name. Sources alone could move there later. The store interface keeps that possible.
  - *Only `annotation.data`*: every annotation reader can read it and annotation editors can change it. It cannot hold raw deliveries, windows or credentials (FR-032).
  - *`kvstore`*: no secondary indexes or conditional updates.
- **Consequence**: `testdata/migration_ids.txt` must be regenerated in the same commit, and the repository says a human does that deliberately. The plan makes it a review gate.

## R3. Relationship to annotations

- **Decision**: Each event is an organization annotation (`dashboard_id = 0`, no alert) plus a `change_event` row that references it. Change surfaces read `change_event INNER JOIN annotation`. The annotation is authoritative for existence, time and text; `change_event` is authoritative for everything else.
- **Rationale**:
  - Retention (FR-034), user edits and deletions, and Explore's tag search work without new code.
  - A hand-written annotation tagged `change` has no `change_event` row, so it cannot pass as a real event.
  - Tags can be edited by users, so they are never used to decide what is a change event.
- **Details found in the code**:
  - `tag.ParseTagPairs` splits on every `:` and keeps only the second part, so `image:repo:v1` loses data. Tags are therefore only a projection, with `:` in values replaced by `_`. Complete labels are in `change_event.labels`.
  - `[annotations] tags_length` defaults to **500 bytes for all tags together**. Label limits are derived from it (R8).
  - `AnnotationTooltipBody` renders `text` as sanitized **HTML**, so markup from a delivery would become live links and formatting. `annotation.text` is stored HTML-escaped (FR-026). `/api/change-events` unescapes it, so a user's edit is shown correctly. Explore's table may show entities such as `&amp;`, which is accepted.
  - `annotation.data` contains only `{"changeEventUid": "..."}`.
- **App Platform annotations**: The injected `annotations.Repository` is the legacy one; only `HTTPServer` wraps it with `NewMigrationRepository`. Change Events writes to legacy storage in every phase.
  - `off` and `proxy-writes`: reads, edits and deletions already fall back to or merge legacy rows.
  - `proxy-all`: tag searches drop legacy rows that are not alerts. `legacyToMerge` is extended to include annotations that have a `change_event` row.
  - Direct use of the new annotation API with the `postgres` or `grpc` backend does not include change events in the preview. This is a documented limitation to close before GA.

## R4. Public dashboards and snapshots

- **Decision**: Enforce the exclusion on the server, in two places in `FindAnnotations`:
  1. set a new `ItemQuery.ExcludeChangeEvents`, which adds `NOT EXISTS (SELECT 1 FROM change_event ...)` in `xorm_store.go`;
  2. skip annotation queries of type `changes`.
- **Rationale**: `FindAnnotations` uses a service identity that can read all organization annotations. A public dashboard with a `change` or `service:x` tag query would otherwise expose events. Any target type other than `tags` is treated as a dashboard query, so an unskipped `changes` target would show dashboard annotations under the wrong name. The exclusion applies even when the toggle is off, because recorded events remain.
- **Snapshots**: Snapshot creation copies panel annotation frames into data that can be public. Frames from the Changes layer are removed when a snapshot is built (FR-029, FR-030).

## R5. Authenticating deliveries

- **Decision**: Order of work for `POST /api/change-events/ingest/:uid`: look up source (`404`) → state (`410`) → declared size (`413`) → recognise format from headers → check header credentials and timestamp → read the bounded body → verify HMAC → rate limit (`429`) → parse and normalise (`400`) → store → `202`.
- **Rationale**:
  - The source is read from the database for every delivery, never cached, so disabling it takes effect on every instance at once (FR-046).
  - GitLab tokens and Argo CD credentials are checked before the body is read. Comparisons use `hmac.Equal`.
  - Recognising Argo CD or Generic can require the body, because a top-level `app` object means Argo CD. A delivery without any known credential header is rejected with `401` before its body is parsed.
  - The sender chooses the format, so each format must be safe alone. Argo CD has no signature and is accepted only on its private URL.
- **Alternatives considered**: Binding a source to one format fails FR-010. Accepting unsigned Argo CD on the ordinary URL was rejected by the specification.

## R6. Keeping the Argo CD credential out of logs and traces

- **Decision**: The private URL is `/api/change-events/ingest/:uid/argocd/:credential`. A new middleware runs **before** `RequestTracing`, moves the credential into the request context, and rewrites `URL.Path`, `URL.RawPath` and `RequestURI` to end in `/argocd`.
- **Rationale**: The request path is recorded by `loggermw` (`path`), `RequestTracing` (`http.url`, `url.path`), the gzip middleware and error messages in `pkg/web`. Removing it once, before all of them, is safer than redacting each. Metrics use the route name, so they are already safe.
- **Details**: `RequestURI` still contains any sub-path prefix, so both forms need handling. The middleware runs whether or not the toggle is on, because a tool may still be sending.
- **Limit**: Reverse proxies in front of Grafana log the full URL. The documentation and setup screen say so.

## R7. Credentials

- **Decision**: Encrypt with `secrets.Service`, one row per credential, with `expires_at` for superseded ones. Add the new columns to the rotator list in `pkg/services/secrets/migrator`.
- **Rationale**: This is the envelope encryption that data sources use. Without the rotator entries, `grafana cli` re-encryption and rollback would leave these secrets unreadable. Encryption happens before the transaction opens, as the service requires. `Service` is marked deprecated for multi-tenant code, so its use needs the standard `//nolint:staticcheck` comment.
- **Rotation**: A new row becomes current and earlier rows get `expires_at = now + 24h`. Immediate revocation deletes them. Expiry is an absolute time, so restoring a source cannot revive a credential (FR-048).
- **Alternatives considered**: Hashing is impossible for HMAC secrets, and FR-005 asks for encryption.

## R8. Labels

- **Decision**:
  - Names match `^[a-zA-Z_][a-zA-Z0-9_]*$`, at most 64 bytes, and may not start with `__`. Values are valid UTF-8 without control characters, at most 200 bytes. At most 10 labels after merging.
  - Merged labels must also fit the tag budget: `tags_length` minus about 110 bytes for internal tags. The check uses the same formula as `validateTagsLength`.
  - Over any limit: `400` for a delivery and for source settings.
  - Internal tags are `change`, `change_kind:<kind>` and `change_source:<uid>`.
- **Rationale**: Names follow alert label syntax because they become silence matchers. The `__` prefix is reserved by Alertmanager and Grafana. Checking at ingest turns a possible storage failure into a clear answer.
- **No derived labels**: Adapters add only `env`. A `repo` or `tool` label would look helpful, but silences match **every** event label, so it would stop Quiet during deploys from matching anything. Repository and format are separate fields.

## R9. Processing model

- **Decision**: The request handler inserts one `change_delivery` row with a pre-assigned event UID and replies. Workers on every instance claim rows with a conditional `UPDATE` and a lease. A local signal starts work at once; a one-second poll covers other instances and restarts.
- **Rationale**: `202` promises that the delivery is not lost on restart. Conditional updates work on SQLite, MySQL and PostgreSQL; `SKIP LOCKED` does not work on SQLite.
- **Making "stop" reliable**: `change_source.generation` increases on every disable, enable, delete and restore. The writing transaction starts with `UPDATE change_source SET write_seq = write_seq + 1 WHERE id = ? AND state = 'active' AND generation = ?`.
  - No matching row: the delivery is discarded.
  - Otherwise the row lock makes a concurrent disable wait, so nothing is written after a disable returns.
  - Enrichment results use the same check. After a stop, the only remaining writes are those that end silences.
- **Retry**: `EnsureTagsExist` can fail inside a PostgreSQL transaction when two workers create the same tag. The worker retries the whole transaction.
- **Alternatives considered**: An in-memory queue loses accepted deliveries. NATS is optional in Grafana.

## R10. Duplicates

- **Decision**: `dedupe_key = sha256(format, event type header, body)` with a unique index on `(source_id, dedupe_key)`. On a conflict:
  - first copy under 24 hours old: count the repeat, update `last_received_at`, return the same event UID;
  - older: move the old row's key aside in the same transaction and insert a new row.
- **Rationale**: A unique index is race-free across instances. The signature timestamp is excluded, so a resent Generic delivery is recognised.
- **Effect on windows**: An identical start extends a window that is still open, and never opens one.

## R11. Deployment identity and ordering

- **Decision**: `deployment_key` is a hash of a canonical tuple:

  | Format | Tuple |
  | --- | --- |
  | GitHub | server origin, repository ID, deployment ID |
  | GitLab | instance origin, project ID, deployment ID |
  | Argo CD | Argo CD URL, application UID, namespace, name, destination cluster |
  | Generic | `deployment.system`, `deployment.id` |

- **Rationale**: The Argo CD key names the **application**, not one sync. If each sync had its own key, an application that syncs repeatedly would restart the six-hour limit every time, which FR-037 is meant to prevent.
- **Ordering**: `change_deployment.last_terminal_at` records the last finish or failure. A later-processed start opens a window only if the tool reported a time after it. A start without a reported time never opens a window once a finish is recorded.

## R12. Silences

- **Decision**: Use `ngalert.AlertNG.MultiOrgAlertmanager` (`CreateSilence`, `UpdateSilence`, `GetSilence`, `DeleteSilence`) through a small interface owned by `changeevents`. The desired state is stored in `change_window`; a reconciler applies it.
- **Rationale**:
  - `SilenceService` checks a user's permissions, but deliveries have no user. Permission was checked when quiet or a target org was configured (R13).
  - Silences live in Alertmanager, outside our transaction. Stored desired state survives restarts.
  - `MultiOrgAlertmanager` is nil when alerting is disabled. That becomes a recorded reason, not a failure.
- **Cases handled**:

  | Case | Handling |
  | --- | --- |
  | Source disabled while a silence is being created | The silence ID is saved only if the window is still wanted; otherwise the silence is deleted at once |
  | Crash after creating, before saving the ID | On retry, look for a silence whose creator is `change-window:<uid>` before creating another |
  | Removed by hand | Before extending, read the silence. If it has expired early, mark the window `removed` and do not recreate it |
  | Update returns a different ID | It was expired in between; delete the new one and mark `removed` |
  | Not found when closing | It may not have replicated yet. Retry each second until success or until the window's end time |
  | Processing is delayed | The end time is counted from when the start was **received**. If it has passed, no window opens |

- **Matchers**: one exact-match matcher per label. A missing alert label is not equal to a non-empty value, so such alerts still page.
- **To verify first**: Alertmanager's behaviour when updating an expired silence comes from upstream knowledge; the module source was not available here. Implementation starts with a test that pins it.

## R13. Permissions across orgs

- **Decision**: `authn.Service.ResolveIdentity(ctx, orgID, user.GetID())`, then evaluate `changesources:write` for that identity. Server admins pass. The resolved identity must have exactly the requested org ID.
- **Rationale**: This is what `AuthorizeInOrgMiddleware` does. For someone who is not a member, the identity is resolved with a different org ID, so the org ID check is essential. Only user identities may add other orgs; service accounts are refused.
- **What counts as "added"**: every requested org without an *active* link. An org that removed the source therefore needs permission again, even if an old form still lists it (FR-045).
- **Update conflicts**: `PUT` requires the current `version` and returns `409` otherwise.

## R14. Enrichment and outgoing requests

- **Decision**: A small HTTP client with two calls per provider (commit; related PR or merge request). It has its own transport: address check in the dialer's `Control` hook, 10-second timeout, 5 MB response limit, and redirects followed only to the same scheme, host and port.
- **Rationale**:
  - Checking in `Control` sees the address actually being connected to, so changing DNS answers cannot bypass it (FR-053).
  - Blocked by default: loopback, link-local, private, unique-local, carrier-grade NAT, unspecified, multicast, and IPv6 forms that embed those IPv4 addresses.
  - Allowed private hosts use the host/CIDR list format of `[security.smtp]`.
  - `go-github` and the GitLab client are in `go.mod`, but these rules are simpler to enforce and test on four plain requests.
- **`github.com`**: Its API is on `api.github.com`. This is the only built-in case where the API host differs from the repository host.
- **HTTP proxies**: With `HTTPS_PROXY` set, the dialer sees the proxy's address. Grafana then resolves and checks the target itself before the request. The proxy resolves the name again, so its own policy is the final control. This is documented.
- **Results**: Cached per `(source, provider, repository, commit)` for 24 hours and copied onto the event, so they outlive the source. Provider excerpts are stored only with the raw delivery.

## R15. Rate limits

- **Decision**:
  - *Authenticated*: a token bucket per source on each instance, plus a count of deliveries stored for the source in the last minute, which applies across instances.
  - *Failed authentication*: a separate bucket per source and client address, checked only **after** authentication fails. It changes the answer from `401` to `429`.
- **Rationale**: Blocking by address before authentication would let an attacker behind the same proxy or NAT block real deliveries. The cost of a failed attempt is limited by checking headers first and by the body limit. The bucket design follows `pkg/registry/apis/provisioning/webhooks/ratelimit.go`.

## R16. "Copy as curl"

- **Decision**: The server builds the command. The body goes in single quotes with `'` written as `'\''`, and is piped to `curl --data-binary @-`. Signatures are computed with `openssl dgst` from `$CHANGE_SOURCE_SECRET` when the command runs.
- **Rationale**: Nothing is expanded inside single quotes. A pipe avoids the Linux limit of about 128 KB for one argument, which a 1 MB body would exceed. Valid JSON cannot contain a NUL byte. Tests run the generated command in a real shell with hostile bodies.

## R17. Feature toggle

- **Decision**: Name `changeEvents`, generated with `LegacyGo`, `LegacyFrontend` and `React`. It is evaluated through OpenFeature on each request and in each worker cycle.
- **Rationale**: New flags are normally named `component.flagName`, and only legacy targets allow a name without a dot. The specification fixes the name for customers. Routes are always registered and return `404` while it is off. Frontend code uses the generated hook, because reading `config.featureToggles` is blocked by lint.

## R18. Frontend

- **Decision**:
  - *Annotation*: a new `GrafanaAnnotationType.Changes` in the built-in Grafana data source, read from `/api/change-events`. It does not use `builtIn: 1`, which identifies the existing "Annotations & Alerts" layer.
  - *Drawer*: one shared `ChangesDrawer`, opened from dashboards and Explore.
  - *Rule page*: a section in `rule-viewer/Details.tsx`.
  - *Explore markers*: passed through the existing `annotations` prop of `GraphContainer`, behind a control that is off by default.
- **Linked dashboards**: Writing into dashboards when a source is linked would need permission on each one and fail for provisioned dashboards. Instead, the frontend adds the layer when it loads a linked dashboard, without marking it changed. If an editor removes it, a disabled, hidden entry is saved, which stops it from being added again.
- **New dashboards**: The layer is added when a variable named `service` first appears on an unsaved dashboard, including from a template or import.
- **"All" and multiple values**: selected values are sent as repeated `service` parameters. "All" expands to the variable's options, or to no filter when it has a custom all-value or more than 100 options.

## R19. Provisioning

- **Decision**: `conf/provisioning/change-sources/*.yaml`, read by a new provisioner in `pkg/services/provisioning/changesources`, with a reload endpoint like the existing ones. An invalid source is reported and left inactive; the others load and Grafana starts.
- **Rationale**: Other provisioners stop at the first error, but FR-002 scenario 2 asks only for *that source* not to be activated.
- **Removal by a receiving org**: If org B stopped a source, reloading the same file does not bring it back. The org must be removed from the file, loaded, and added again.

## R20. Auditing, metrics and analytics

- **Decision**: One structured entry per administrative action from the logger `changeevents.audit`, with action, source, org and acting user. Open source Grafana has no audit service for `/api` routes, and Enterprise auditing works from the request, so both are covered.
- Metrics follow `contribute/backend/instrumentation.md`; see [contracts/configuration.md](contracts/configuration.md).
- Backend usage statistics report sources by type. The frontend reports drawer opens and whether a loaded dashboard has the Changes annotation.

## Needs confirmation

None of these blocks task generation. Each has a working default.

| # | Question | Default in this plan | Who |
| --- | --- | --- | --- |
| 1 | Are nine new SQL tables acceptable, given the policy on migrations? | Yes, for the reasons in R2 | Backend platform, before the first migration merges |
| 2 | The twelve deviations from the PRD in the specification | Follow the specification | Product and engineering owners |
| 3 | GitHub and GitLab environment names win over a source's `env` label. If GitHub says `production` and alerts say `prod`, silences match nothing | Follow FR-022; warn in the form and record it on the event | Product owner |
| 4 | A person with `changesources:write` can silence alerts without having silence permissions | Follow the specification; document it | Alerting squad |
| 5 | Which team owns the package (`CODEOWNERS`, toggle owner)? | `@grafana/grafana-backend-services-squad`, which owns annotations | Engineering management |
| 6 | Limitation with App Platform annotation backends (R3) | Accept for the preview, resolve before GA | Annotations owners |
