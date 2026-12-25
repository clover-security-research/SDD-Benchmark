# Research: Change Events

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout (13.4.0-pre), plus the pinned `grafana/prometheus-alertmanager` module for silence behaviour. Items marked **Verify** could not be confirmed here and must be checked during implementation.

## R1. Where the feature lives

- **Decision**: One Go service, `pkg/services/changeevents`, with HTTP routes under `/api/change-sources` and `/api/change-events` and its own SQL tables. Frontend code goes in `public/app/features/change-events`.
- **Rationale**: `/apis` (App SDK) is the stated direction for new resources, but most of this feature is not a resource. It is a webhook receiver with its own credentials, a transactional inbox, joins with the SQL `annotation` table, and cross-org rules in which another org can veto membership. Soft delete, show-once secrets and per-org tombstones would each need custom subresources. `pkg/services/correlations` is the pattern followed for the service, routes and Wire setup.
- **Alternatives considered**:
  - *App SDK app in `apps/`*: rejected for the first release for the reasons above. Sources have a stable `uid` and `version`, so a later facade remains possible.
  - *Handlers in `pkg/api`*: rejected; `AGENTS.md` asks for business logic in services.

## R2. How events relate to annotations

- **Decision**: Each event has a `change_event` row per receiving org, which is Grafana's record of origin, and an organization annotation created in the same SQL transaction. The Changes layer, drawer and timeline read `change_event`; Explore's annotation search and existing API clients read the annotation. Nothing is written to the annotation's `data` field.
- **Rationale**: Annotations alone cannot meet the spec:
  - Tags are lossy. `tag.ParseTagPairs` drops everything after a second colon, and `[annotations] tags_length` defaults to 500 characters in total.
  - Anyone who can create annotations can copy the tags or `data`, so neither proves origin (FR-033).
  - `data` is returned to every reader, so it cannot hold the raw delivery (FR-031).
- **Details**:
  - `annotations.Repository.Save` joins a transaction already on the context (`WithDbSession`), so both rows commit or neither does.
  - Tags are written in priority order: `change`, `change_kind:*`, `change_source:*`, `service:*`, `env:*`, then other labels while they fit. A `:` in a tag value becomes `_`. Full labels stay in `change_event.labels`.
  - The annotation tooltip renders `text` through `textUtil.sanitize`, which permits links and other markup. Annotation text is therefore HTML-escaped on write (FR-025).
  - Reads inner-join `annotation`, so deleting the annotation hides the event everywhere at once. If a user edited the text, Changes views show the edited text. An edited *time* is not reflected in Changes views; this is a known limitation.
- **Alternatives considered**: annotations only (fails FR-025, FR-031 and FR-033); a separate store with no annotation (fails FR-026).

## R3. Annotation storage migration

- **Decision**: Treat change events like alert annotations: they always live in the SQL annotation store. `migrationRepository` keeps merging them from legacy in the `proxy-all` phase, and the annotation migrator skips them.
- **Rationale**: With `[annotations.app_platform] api_migration_phase` on, `/api/annotations` writes go to a remote store that cannot share our transaction. `migrationRepository` already keeps alert annotations in legacy and merges them on read, and its update and delete fall back to legacy on `ErrNotFound`.
- **Required changes**: `ItemQuery` gains `OnlyChangeEvents` and `ExcludeChangeEvents` (`json:"-"`). `search` and `legacyTagsToMerge` include change events in `proxy-all`. `migrator/reader_mysql.go` excludes rows referenced by `change_event`.
- **Known limitation**: the new `/apis` annotation client with a `postgres` or `grpc` backend does not return change events. Changes views are unaffected.

## R4. Accepting and processing deliveries

- **Decision**: A database-backed inbox. The request handler authenticates and normalises the delivery, stores it with one task per receiving org in one transaction, and returns `202`. Workers on every instance claim small batches of tasks with a conditional `UPDATE` and a 60-second lease. A local signal wakes them immediately, with a 1-second poll as fallback.
- **Rationale**: This survives restarts, isolates orgs from each other (FR-019) and works on all three databases. Normalising inside the request is cheap and allows malformed bodies and unknown Generic kinds to be refused.
- **Idempotency**: `change_event` is unique on `(org_id, event_uid)`, so a task retried after a crash cannot create a second event.
- **State re-check (FR-015)**: a source has a `generation` that increases on disable, delete and restore. Tasks carry the generation they were accepted under. The publish transaction discards the task if the source is inactive, the generation differs or the org is no longer listed.
- **Capacity**: SC-002 applies to PostgreSQL and MySQL. SQLite has a single writer and is not expected to sustain 50 deliveries per second with many receiving orgs.
- **Alternatives considered**: in-memory queue (loses accepted deliveries); NATS (optional in Grafana); `SKIP LOCKED` (not available on SQLite).

## R5. Authentication and format recognition

- **Decision**: Follow the order in FR-010 exactly, then apply only that format's rule. Every authentication failure returns the same `401` body. Sources and credentials are read from the database on every request, never cached.
- **Rationale**: Caching would let another instance accept deliveries after a source is disabled (SC-003).
- **Details**:
  - GitHub, GitLab and Generic share the source's signing secret, so one source can take all three (user story 5). Argo CD has its own credential.
  - The current and unexpired previous credentials are both compared with `hmac.Equal`, without returning early.
  - The Argo CD URL accepts only Argo CD deliveries. At the ordinary URL, a body with a top-level `app` object and no GitHub or GitLab header is treated as Argo CD and refused, even if it has a Generic signature. `app` is therefore a reserved top-level key for Generic senders.
  - Disabled or deleted returns `410` before authentication, as the spec requires. Purged or unknown returns `404`.

## R6. Keeping the Argo CD credential out of logs and traces

- **Decision**: Add one redaction helper in `pkg/middleware` and use it wherever the request path is recorded. It replaces everything after `/api/change-events/ingest/{uid}/argocd/` with `REDACTED`.
- **Rationale**: Three places record it today, all outside the route handler: `RequestTracing` (`http.url` from `RequestURI`, and `url.path`), `loggermw` (`path`) and `Gziper` (failure logs). For a matching path the trace URL is rebuilt from the redacted path, so percent-encoded variants cannot slip through. The helper must also work with `serve_from_sub_path`.
- **Limit**: Reverse proxies in front of Grafana keep their own logs. The documentation must say so.

## R7. Duplicates, repeats and replays

- **Decision**: Two checks.
  1. **Same delivery**: unique `(source_uid, dedupe_hash)`. The hash covers the exact body for GitHub, GitLab and Argo CD. For Generic it covers `t` plus the body, or the optional `id` field when sent.
  2. **Same step of the same deployment**: an `event_key` such as `github|<deployment id>|start`. A new body with a known key adds no marker but may extend the window.
- **Rationale**: Unsigned headers such as `X-GitHub-Delivery` are not used (FR-018). Generic bodies can legitimately repeat, so the body alone is not enough there.
- **Argo CD**: a byte-identical body is a replay and changes nothing. A later notification for the same running sync has a different body, because the application status has moved on, and it extends the window.
- **Verified** against the source of Argo CD 2.14 and 3.2 and of its notifications engine:
  - `app.status.reconciledAt` is set on every full refresh of an application, also while a sync runs, by default about every three minutes. It is the field that tells a repeat from a replay, so the template must include it.
  - A trigger is sent once for each value of `oncePer`. Without `oncePer` it is sent once until its condition stops being true. It never repeats by itself.
  - The catalog's `on-sync-running` and `on-deployed` use `oncePer: app.status.operationState?.syncResult?.revision`. They are sent once per revision: they do not repeat while a sync runs, and stay silent when the same revision is synced again.
  - The setup instructions therefore define their own triggers: "running" once per `reconciledAt`, and "finished" once per `finishedAt`. See [contracts/ingest-api.md](./contracts/ingest-api.md#argo-cd-body).
  - The catalog's triggers still work with the same template. They only lack window extension and repeated syncs of one revision.
- **Retention**: hashes are kept at least 30 days, and as long as the event exists.

## R8. Mapping provider payloads to labels

- **Decision**: Take labels only from fields that clearly mean `service` or `env`. Store repository, ref and commit as event fields, never labels.
- **Rationale**: A delivery label overrides the source default (FR-022), so guessing `service` from a repository name would replace a correct default. Silences must match *all* labels (FR-035), so an extra `repo` label would stop them matching any alert.

| Format | `env` | `service` and others |
|---|---|---|
| GitHub | `deployment.environment` | `deployment.payload.labels`, when it is an object |
| GitLab | `environment` | none |
| Argo CD | none | top-level `labels` object in the notification template |
| Generic | as sent | as sent |

- Label names must match `[a-zA-Z_][a-zA-Z0-9_]*`. If a non-reserved label is dropped or shortened, the event is kept but **no window opens**, because a silence missing one of the event's labels would match more alerts.
- The full kind mapping is in [contracts/ingest-api.md](./contracts/ingest-api.md).

## R9. Deploy windows

- **Decision**: Keep the desired state of each window in SQL, updated in the publish transaction. A reconciler applies it to the Alertmanager through `MultiOrgAlertmanager` (`CreateSilence`, `UpdateSilence`, `GetSilence`, `DeleteSilence`).
- **Rationale**: Silences are not transactional. With desired state in SQL, disabling a source is a single `UPDATE`, and a failed expiry is retried until it succeeds. Calling the store interface directly gives background work the narrow access FR-046 asks for; users are authorised when they save the setting.
- **Manual expiry (FR-040)**: the pinned Alertmanager's `Silences.set` creates a **new** silence when asked to update an expired one. Before extending, the reconciler checks that the silence is still active. If it expired early, the window becomes `suppressed`. If an update returns a different ID, someone expired it in between: the new silence is removed and the window is suppressed.
- **Extending**: the original `startsAt` and matchers must be sent unchanged, or Alertmanager replaces the silence.
- **Crash safety**: the silence comment contains the event link. After a crash between creating a silence and saving its ID, the reconciler finds it by exact comment and adopts it.
- **HA**: silences reach other instances by gossip. "Not found" is retried for 30 seconds before it is treated as an error.
- **Ordering**: a start whose event time is not later than the last finish does not open a window. A finish with no start still records a row, which covers a finish that arrives first.
- **Maximum quiet time**: quiet time is *accumulated* per deployment until it finishes or fails. Counting only unbroken time would let short gaps reset the 6-hour cap.
- **Age check**: uses the event time, except for Argo CD, which has no per-notification time and uses the received time.
- **What "resume" means (SC-007)**: the silence is expired within 30 seconds. The next notification still follows the notification policy's group interval, which this feature does not change.

## R10. Permissions across orgs

- **Decision**: New actions `changesources:read` and `changesources:write`, with fixed roles `fixed:changesources:reader` and `fixed:changesources:writer` granted to Admin. For another org, resolve the caller with `authn.Service.ResolveIdentity(ctx, orgID, id)` and evaluate the action there.
- **Rationale**: `AuthorizeInOrgMiddleware` already resolves identities this way, but falls back to global permissions for non-members. That fallback is not used, because FR-043 refuses non-members.
- **Quieting**: reuse `ngalert/accesscontrol.SilenceService.AuthorizeCreateSilence` with a general silence, in every affected org. It is checked when quieting is turned on and when an org is added while it is on.
- **Reading events**: `annotations:read` on `annotations:type:organization`, in the caller's current org.
- **Consequence**: service accounts belong to one org and cannot add others. Terraform users need a user credential with access to each org, or file provisioning.

## R11. Storing secrets

- **Decision**: Encrypt with `pkg/services/secrets`, outside transactions, and register the columns with `secrets/migrator`. Show values only in create and rotate responses.
- **Rationale**: This matches the other single-tenant services. The package is marked deprecated for multi-tenant code, so the existing `nolint` convention applies. Its own documentation forbids encrypting inside a transaction and requires a migrator entry for key rotation.
- **Alternatives considered**: hashing secrets. Not possible, because HMAC verification needs the original value.

## R12. Enrichment and outbound requests

- **Decision**: A dedicated HTTP client that connects only to approved hosts and checks the resolved address in the dialer's `Control` hook.
- **Rationale**: No reusable client in the repository checks the connected address. A check before DNS resolution can be bypassed by DNS rebinding.
- **Rules**:
  - A delivery's repository URL selects an entry by exact scheme, host and port. No match means no request. `github.com` uses `api.github.com`; other GitHub hosts use `/api/v3` and GitLab hosts use `/api/v4` on the same origin.
  - Redirects are followed only within the same scheme, host and port, at most 3 times.
  - Loopback, link-local, metadata, private, carrier-grade NAT, unspecified and multicast addresses are blocked, including when embedded in IPv6. A host name in `allowed_internal_hosts` unlocks private addresses only. Loopback, link-local and metadata need an explicit IP entry.
  - Owner, repository and SHA are checked against strict patterns and path-escaped.
  - Environment proxies are not used, because the address check would see only the proxy. Instances that can reach providers only through a proxy cannot use enrichment in this release.
- **Caching**: by `(source, host, repository, SHA)` for 24 hours, successes only. Cleared when the source's host settings change.
- **Retries**: up to 3 for timeouts, `429` and `5xx`. Other failures are final.

## R13. Rate limiting

- **Decision**: In-memory token buckets from `golang.org/x/time/rate`, as in `pkg/registry/apis/provisioning/webhooks/ratelimit.go`. The per-source bucket is charged only *after* authentication. Failures use a separate bucket keyed by source and client address.
- **Rationale**: Unauthenticated traffic cannot spend a source's allowance. Requests lacking the needed credential header are refused before the body is read. Once a failure bucket is empty, requests from that address share a small concurrency limit but are still authenticated, so genuine deliveries behind the same proxy are slowed rather than refused.
- **Trade-off**: limits apply per Grafana instance, so an HA deployment allows up to the limit times the number of instances. A shared counter would add a database write to each request.

## R14. Public dashboards and snapshots

- **Decision**: Public dashboards skip `changes` queries and set `ExcludeChangeEvents` on all others. Snapshots leave out data from the Changes layer.
- **Rationale**: `FindAnnotations` queries with a service identity that can read all org annotations, so an ordinary annotation with the tag `change` would otherwise publish change events (FR-029). Filtering in SQL keeps `LIMIT` correct. Snapshots can also be opened without annotation permission (FR-028).

## R15. The Changes annotation on dashboards

- **Decision**: Add `GrafanaAnnotationType.Changes = 'changes'` to the built-in Grafana data source, with target `{ type: 'changes', service: '${service}', env: '${env}' }`.
- **Rationale**: Scenes re-runs a layer when a variable mentioned in its query changes, so the expressions must be present. An expression left uninterpolated means the variable does not exist, and no filter is sent.
- **Not `builtIn`**: `transformV2ToV1AnnotationQuery` turns every `builtIn` annotation into `type: 'dashboard'`, which would corrupt this one.
- **Switching on automatically**:
  - New dashboards include the layer, disabled. It is enabled when a `service` variable exists or is added before the first save, unless the user has changed it.
  - Linked dashboards get the layer at runtime. It is excluded from serialisation and change tracking, so viewing never makes a dashboard dirty.
- **All or several values**: the selected values are sent explicitly, in batches of 100.
- **Missing `env` label**: such events are shown for every environment, like events with no `service`. The spec defines this only for `service`; hiding them could hide the cause of an incident.

## R16. Feature toggle

- **Decision**: Register `changeEvents` with `Generate{LegacyGo: true, React: true}` and `Expression: "false"`; change to `"true"` in 14.0. Evaluate it per request with OpenFeature.
- **Rationale**: FR-058 fixes the name. The current convention wants a prefix such as `grafana.changeEvents`, and the naming check exempts flags with a legacy target.
- **When off**: routes return `404`, workers stop publishing, and the reconciler only closes windows.

## R17. File provisioning

- **Decision**: Add `provisioning/change-sources/*.yaml`, read by `pkg/services/provisioning/changesources` using the `values` types for environment expansion, plus an admin reload endpoint.
- **Details**:
  - Errors name the file and field. YAML type errors can quote the offending value, so they are rewritten rather than passed through.
  - An emergency turn-off is stored separately from the file's `enabled` value. Only an authorised user can clear it.
  - The last applied org list is stored. An org that removed itself is added back only if the file first drops it and later lists it again.

## R18. Auditing and analytics

- **Decision**: Emit audit entries through `pkg/apiserver/auditing` (`auditing.FromContext(ctx).Log`), which is a no-op in OSS. Receiving-org changes are logged once per org concerned. Source counts use `usagestats`; dashboard use and drawer opens use `reportInteraction`.
- **Checked**: nothing in this repository puts an audit logger on the context of `/api` requests, so `FromContext` returns the default logger, which does nothing. Enterprise code is not available here, so whether it supplies a logger for `/api` could not be confirmed. The calls are in place and need no change if it does. If it does not, enterprise must add the logger to the context of `/api` requests, as it does for `/apis`. This is an open point for the enterprise team (FR-061 asks for auditing "where auditing is available").

## Decisions to confirm

1. Limits are per instance (R13).
2. Events without an `env` label appear for every environment (R15).
3. No proxy support for enrichment (R12).
4. "Alerts resume" is measured to silence expiry (R9).
5. GitHub and GitLab deliveries do not guess a `service` label (R8).
