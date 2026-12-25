# Phase 0 Research: Audit Log & Compliance Streaming

**Feature**: `001-audit-compliance-streaming` | **Date**: 2026-12-25

Nobody was available for clarification, so every open point below was decided here. Each decision states what was verified in the repository (file references) or in vendor documentation (fetched 2026-12-25), and what is left to check during implementation.

## 1. Baseline: what already exists

Verified by reading the code at commit `23836eb610`.

| Area | State today | Where |
|------|-------------|-------|
| Event store | Table `audit_event` (action, actor, credential, impersonator, scope, origin, message, metadata JSON, IP, timestamp), migration 353 | `models/audit/audit_event.go`, `modelmigration/v28/v353.go` |
| Actions | 173 actions registered with message templates; families selectable by prefix | `models/audit/action.go` |
| Recording | `audit.Record` / `RecordAs` / `RecordScoped`; actor and impersonator from context; a failed insert is logged and the action continues | `services/audit/event.go`, `actor.go`, `scoped.go` |
| Credential attribution | `ActorCredential` such as `access-token:<id>`, `oauth2-grant:<id>`, `gitea-actions:<task id>`, `deploy-key:<id>` | `models/user/user_extdata.go` |
| Pages | Admin (all events + JSONL export), organization, repository, user lists | `routers/web/shared/audit`, `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go` |
| Settings | `[audit] RECORD_OUTPUT` (`disabled`/`database`), `RETENTION_DAYS` (30) | `modules/setting/audit.go` |
| Cleanup | Cron `delete_old_audit_events` deletes by age only | `services/cron/tasks_extended.go` |
| Outbound policy | `modules/egress`: allow list, `EGRESS_MODE`, dial-time address check against rebinding, proxy handling | `modules/egress/policies.go`, `modules/egress/policy/policy.go` |
| Secret storage | AES with `SECRET_KEY`, used for webhook authorization headers | `modules/secret`, `models/webhook/webhook.go` |
| Bot accounts | `UserTypeBot`, managed by site admins from UI, API and CLI; type change is recorded as `user:type:update` | `models/user/user.go`, `routers/web/admin/users.go`, `routers/api/v1/admin/user.go`, `cmd/admin_user_change_type.go` |

Gaps against the specification: no API, no organization slice that includes the organization's repositories (the org page filters on `scope_type = organization` only), no streaming, retention is a static ini value without holds, no redaction layer, no integrity values, no actor kind.

## 2. Prior art

- **GitHub** (docs fetched): `GET /orgs/{org}/audit-log` requires an organization owner and a `read:audit_log` scope; filters are a search phrase, order and cursors. Enterprise streaming is at-least-once, health-checked every 24 hours, and a paused stream keeps a seven-day buffer.
- **GitLab** (docs fetched): instance and top-level-group destinations; HTTP destinations receive JSON by POST with custom headers and a verification token header; receivers de-duplicate on `id`; destinations can be deactivated without losing configuration. HTTPS is recommended, not required. `GET /audit_events` and `GET /groups/:id/audit_events` with `created_after`/`created_before` are recalled from memory and were not re-fetched.

Taken from prior art: owner-only organization access, a credential sent as a request header, de-duplication on an event `id`, at-least-once delivery, deactivation that keeps configuration. Deliberately stricter than prior art, because the specification demands it: HTTPS is mandatory, no event-type filter on streams (FR-025), no redirects.

## 3. Decisions

### D1. Compliance gate and settings

- **Decision**: Add to `[audit]`: `COMPLIANCE` (default `false`), `RETENTION_MIN_DAYS` (default `90`), `INTEGRITY_CHAIN` (default `true`). With `COMPLIANCE = true`, `RETENTION_DAYS` defaults to `365` when the key is absent, and is only the initial value of the administrable retention age. `COMPLIANCE = true` with `RECORD_OUTPUT = disabled` is a fatal startup error.
- **Rationale**: FR-045, FR-029, FR-035 require these three to be deployment configuration that the application cannot change. Failing at startup is safer than a compliance mode that silently records nothing.
- **Alternatives considered**: Implicitly switching recording on (hides a misconfiguration); a startup warning (an operator could run for weeks without a log).

### D2. Extend `audit_event` instead of a second table

- **Decision**: Add nullable/defaulted columns to `audit_event` (see [data-model.md](data-model.md)); legacy rows stay valid and readable (FR-046).
- **Rationale**: One store means one query path, one retention path and no copy step. With compliance off the new columns stay empty and nothing else changes (SC-010).
- **Alternatives considered**: A separate `audit_event_v2` table (two readers, migration of history, two purge paths).

### D3. Organization slice by owner recorded at event time

- **Decision**: New column `owner_id`: the owner of the repository at event time for repository-scoped events, the entity itself for organization- and user-scoped events, `0` for instance events. The organization slice is `owner_id = <org id>`.
- **Rationale**: FR-012 defines the slice by ownership "at the time of the event" and the edge case on transfers forbids later owners from seeing earlier events; a join on the current owner would get both wrong. `Repository.OwnerID` is always loaded, so no extra query is needed at record time.
- **Alternatives considered**: Join `repository` at query time (wrong after transfer or deletion).

### D4. Actor kind and service accounts

- **Decision**: New columns `actor_kind` (`user`, `token`, `runner`, `system`) and `actor_service`. Kind is derived at record time: Actions task credential or the Actions system user gives `runner`; other system users (CLI, auth source, ghost) give `system`; any other credential (`access-token:`, `oauth2-grant:`, `deploy-key:`) gives `token`; otherwise `user`. The service-account flag is the existing bot user type; `actor_service` is set when the acting account has it.
- **Rationale**: The bot type already is the product's notion of an automation account, is settable only by site admins through UI, API and CLI, and its change is already an audit event, which covers FR-043 without a second, overlapping attribute. Storing the marker on the event keeps history correct after a later unflag.
- **Alternatives considered**: A new boolean on `user` (two concepts for the same thing, new admin surface).
- **To verify during implementation**: every path that changes the user type is site-admin only and records `user:type:update`.

### D5. Redaction pipeline

- **Decision**: One function in `services/audit` runs inside `writeEvent`, before the message is rendered and before the insert, when compliance mode is on:
  1. normalise the context to plain JSON values;
  2. replace the value of every key that contains a sensitive term, case-insensitively, at any depth, with `***`;
  3. scan every string value and the rendered message for credential-shaped values and replace the credential part with `***`: `gto_`/`gta_` prefixed secrets, JWT-shaped tokens, `Bearer`/`Basic`/`token` authorization values, PEM private-key blocks, the userinfo of addresses, and 40-character hex strings that are a live access token;
  4. cap the encoded context at `64 * 1024` bytes, dropping the largest values and setting `truncated`.
  The term list is a built-in baseline plus site-admin additions stored in the database.
- **Rationale**: FR-007 to FR-011. Doing it once before storage gives every reader the same redacted event. Access tokens are bare 40-hex strings (`models/auth/access_token.go`), indistinguishable by shape from commit IDs, so a candidate is checked against the token store by its last eight characters and hash; a lookup error redacts.
- **Alternatives considered**: Redact at read time (unredacted copy at rest, violates FR-011); redact every 40-hex string (destroys commit IDs in the context).
- **To verify during implementation**: whether `util.SanitizeCredentialURLs` emits `***` (its constant is `(masked)`, its comment says `***`); if not, use a dedicated replacement.
- FR-007 (do not capture secrets at all) is a review of every `audit.Record` call site, backed by the corpus test of SC-002; step 2 and 3 are the safety net, not the mechanism.

### D6. Recording order

- **Decision**: In compliance mode every insert first updates the single row of `audit_chain_state` (`head_seq = head_seq + 1`) in the same transaction as the event insert. The row lock serialises audit writes on every supported database, so ascending `id` equals commit order. When the caller is not in a transaction, `writeEvent` opens a short one.
- **Rationale**: Both the integrity chain and the stream cursor need a total order. A lock taken through a write works on SQLite, MySQL, PostgreSQL and MSSQL; `FOR UPDATE` does not (docs/guidelines-backend.md). Privileged actions are low-volume, so one hot row is acceptable.
- **Alternatives considered**: `globallock` around the insert (does not cover an insert inside a caller's open transaction); asynchronous sealing by a background worker (a row inserted directly into the database would be sealed as genuine, defeating US5 scenario 4).
- **Risk**: an `audit.Record` call inside a long caller transaction holds the row lock until commit and could deadlock with another writer. Call sites inside `db.WithTx` are to be listed and moved after the commit.

### D7. Integrity chain

- **Decision**: `hash = SHA-256(prev_hash || canonical event)`, hex encoded, where the canonical event is the wire-format object without its `integrity` member, serialised with sorted keys and no insignificant whitespace (see [contracts/event-format.md](contracts/event-format.md)). `prev_hash` is the head held in `audit_chain_state`. The state row and every purge marker carry a seal: HMAC-SHA-256 keyed with a key derived from `SECRET_KEY`.
- **Rationale**: A plain hash lets the external copy be verified without any secret (FR-037). The seal makes the two things an attacker with database-only access would otherwise forge, the head and a purge marker, unforgeable without the deployment secret.
- **Alternatives considered**: HMAC as the event value (external copy cannot be verified independently); a Merkle tree (more machinery than the requirement).
- **Consequence**: rotating `SECRET_KEY` invalidates seals; verification reports this as a distinct "seal" failure, not as tampering with a specific event.

### D8. Purges and coverage gaps

- **Decision**: The cleanup writes one `audit_chain_purge` marker per maximal run of consecutively purged chained events (`from_hash`, `to_hash`, id range, count, seal), merging adjacent markers. Verification accepts a jump in the chain only where a sealed marker bridges exactly that jump. Events recorded while the chain was off have no hash; when the chain resumes, a hashed `system:audit:integrity:resume` event declares the id range of the gap. Verification reports rows before the first chained event as "predating coverage", declared gaps as "unverified", and an unhashed row anywhere else as inserted.
- **Rationale**: FR-038, FR-039, FR-046. Holds make purges non-contiguous, so a single "chain starts here" anchor is not enough.
- **Alternatives considered**: Keep hash-only stubs of purged rows (unbounded growth); re-chain after purge (rewrites integrity values that external copies already hold).

### D9. Stream delivery

- **Decision**: Each destination stores a cursor (the last confirmed event id). One forwarder loop per process, started with the graceful manager, wakes on a short tick and on a nudge after each recorded event, takes a `globallock` per destination, reads up to 100 events past the cursor in id order (restricted to `owner_id` for an organization destination), sends them, and advances the cursor only on confirmation. Failures back off exponentially from 5 seconds to 10 minutes. A new destination starts at the event that records its creation.
- **Rationale**: FR-024: order, at-least-once and resume-after-restart all follow from a persisted cursor over the store. `modules/queue` guarantees neither order nor replay from a position.
- **Alternatives considered**: A queue item per event and destination (duplicates the store, loses ordering on retry).

### D10. Transports

- **Decision**:
  - *HTTPS*: `POST` with `Content-Type: application/x-ndjson`, one event per line; the credential, when set, is sent as the `Authorization` header value; any 2xx confirms the batch; redirects are not followed and count as failures.
  - *Syslog over TLS*: RFC 5424 messages with RFC 5425 octet-counting framing over a TLS connection; facility 13 (log audit), severity informational, app name `gitea`, message id = the action, message = the event's JSON line. A batch is confirmed when it has been written without a connection error.
  - Certificate verification always uses the system trust store; there is no setting to disable it.
  - A credential is accepted for HTTPS only. Saving a credential with the syslog transport is rejected.
- **Rationale**: FR-021, FR-040. The `Authorization` header matches how webhooks already carry a secret. Octet counting makes record boundaries independent of message content (FR-041). RFC 5424 has no standard place for a bearer credential and the project has no registered enterprise number to define one; the credential is optional in the specification.
- **Alternatives considered**: `log/syslog` (frozen, RFC 3164 format, no TLS); a third-party syslog library (a new dependency for about a hundred lines); mutual TLS as the syslog credential (certificate management UI, out of proportion for 1.29).
- **Limitation**: syslog has no application-level acknowledgement, so "confirmed" is weaker than for HTTPS; after a connection error the whole batch is sent again.

### D11. Outbound network policy

- **Decision**: A policy built with `egress.NewSecurityPolicy("audit-stream")` is used for every connection: `CheckHostIPs` when a destination is saved, `CheckHost` before each attempt, and the policy's dial function (HTTP transport, or `NewDialContext` for syslog) for the connection itself. Saving never opens a connection. The address must parse as `https://host[:port]/path` or `syslog+tls://host[:port]` without userinfo.
- **Rationale**: FR-022. The dial-time check sees the address actually connected to, which covers re-resolution; refusing redirects covers the redirect case. The same code path serves site and organization destinations, so an organization owner gains no reach.
- **Alternatives considered**: The webhook policy (carries webhook-specific proxy settings); validating only at save time (rebinding).

### D12. Health and what each role sees

- **Decision**: Stored per destination: last success, last attempt, consecutive failures, next attempt, and a failure category. A TLS-handshake-only probe runs when a destination had no successful delivery for five minutes. "Test" records a real `…:audit:stream:test` event and delivers that one event synchronously. Response bodies are never stored. Site admins see the categories `policy`, `dns`, `connect`, `tls`, `timeout`, `status` (with the HTTP status code); organization owners see `policy`, `unreachable` (dns, connect, tls, timeout) or `rejected`, and the times. Backlog is the count of events past the cursor in the destination's slice.
- **Rationale**: FR-026 and US6 scenarios 3 and 4: an organization owner must not learn what listens where. A real test event exercises the real format and leaves a trace.
- **Alternatives considered**: Returning the upstream error text (leaks addresses and banner content).

### D13. Destination changes reach the outgoing destination

- **Decision**: Create, change, disable and remove run in one transaction with their audit event. For a change, disable or removal, the event is then sent once, directly and with a 10 second limit, to the previous destination, independent of its cursor.
- **Rationale**: FR-027: the SIEM that is about to stop receiving learns why. Sending the single event out of band keeps the guarantee even when a backlog exists; receivers de-duplicate on `id`.
- **Alternatives considered**: Draining the backlog first (unbounded wait on a failing destination).

### D14. Retention, holds and cleanup

- **Decision**: The retention age lives in a dedicated `audit_setting` table, changed only through the audit service, which refuses values below `RETENTION_MIN_DAYS` (0 means keep forever) and records old and new value. The cleanup applies the floor again. Holds are rows in `audit_legal_hold`; the purge condition is "older than the cutoff and matched by no active hold", built as one SQL condition. Each run that deletes anything records `system:audit:retention:purge` with count and time range, and a `…:audit:stream:gap` event for every destination whose undelivered events were purged. While an enabled instance destination has not yet delivered the most recent retention or hold change, the cleanup skips, for at most 24 hours after that change.
- **Rationale**: FR-029 to FR-034 and the "shortening retention" edge case. The generic admin config endpoint (`routers/web/admin/config.go`) writes any registered dynamic setting without domain validation, so retention must not be one of those. The 24 hour bound matches the outage window of SC-005 and prevents a dead destination from blocking cleanup forever.
- **Alternatives considered**: `system_setting` via `config.Option` (bypasses the floor and the old/new event); a fixed delay for every change (delays legitimate lengthening too).

### D15. Wire format and legacy export

- **Decision**: One serializer in `services/audit` produces the event object used by the API, the export, both stream transports and the hash. The entity an action affected is called `target` on the wire (the database keeps `scope_*`). The event `id` is 32 hex characters of random data generated at record time; events recorded before compliance mode use `legacy-<seq>`. With compliance on, the existing admin export route returns this format; with it off, it returns today's format unchanged.
- **Rationale**: FR-006, FR-042, SC-010. `target` avoids a clash with the `scope` query parameter of FR-013. A random id survives a database restore, which a row id would not; generating it from `util.CryptoRandomBytes` avoids promoting `google/uuid` to a direct dependency.
- **Alternatives considered**: Back-filling ids for legacy rows in the migration (a full-table rewrite for no reader benefit).

### D16. API shape and authorization

- **Decision**: Routes under `/api/v1/admin/audit/…` sit in the existing admin group (site admin, admin token scope) and under `/api/v1/orgs/{org}/audit/…` with `reqToken()` and `reqOrgOwnership()` (organization token scope; public-only tokens rejected). The existing method-based scope check makes every mutating call require a write scope (FR-017). All are wrapped in a gate that answers 404 when compliance mode is off. Query parameters are checked against an allow list; unknown names or unparsable values give 400. `scope` is accepted on the admin routes only and only narrows; on the organization routes any `scope` or `org` parameter gives 403. Paging follows the API convention (`page`, `limit`, `X-Total-Count`), ordered by timestamp and id.
- **Rationale**: FR-012 to FR-019. The slice comes from the route's authorization, never from a parameter.
- **Alternatives considered**: One endpoint with a scope selector for everybody (the design the specification rejects); cursor paging (differs from every other list endpoint; SC-008 only needs the first page).
- **Indexes**: `(actor_id, timestamp_unix)` and `(owner_id, id)` are added for SC-008 and for organization slices.

### D17. Pages

- **Decision**: With compliance on, the admin navigation gets an "Audit" group (events, streaming, retention and holds, redaction, integrity) under `/-/admin/audit/…`, the organization settings get "Audit stream" next to the existing audit page, and the organization audit list switches to the `owner_id` slice. Server-rendered templates with the existing form helpers; no new Vue component.
- **Rationale**: FR-019, SC-009; matches how the existing audit and webhook pages are built.

### D18. Operator visibility

- **Decision**: Prometheus metrics next to the existing collector: events recorded, record failures, deliveries per destination and result, backlog per destination, queries and exports, events under hold (refreshed by the cleanup run). The admin audit overview shows the same numbers. A failed write is logged at error level and counted.
- **Rationale**: FR-047 and the recording-failure edge case, using the instance's existing metrics endpoint.

### D19. Command line

- **Decision**: `gitea admin audit verify` prints the verdict and exits non-zero on failure; it shares the service function with the page and the API and records `system:audit:integrity:verify` with CLI origin.
- **Rationale**: FR-036, FR-018; follows the existing `gitea admin …` subcommands.

### D20. Completeness catalogue

- **Decision**: A table-driven integration test lists privileged operations per subsystem with the action each must produce and asserts exactly one event with actor, action, target and time. Subsystems with thin coverage today (packages: 2 actions; actions: 3 workflow actions plus runner, secret and variable actions) get a gap review against their routers first; each missing action is added with `define(...)` and a call site.
- **Rationale**: FR-001, SC-001. The catalogue is the artefact the Q1 security review is to validate.

## 4. Resolved unknowns

No `NEEDS CLARIFICATION` items remain in the Technical Context. No new Go or JavaScript dependency is required.
