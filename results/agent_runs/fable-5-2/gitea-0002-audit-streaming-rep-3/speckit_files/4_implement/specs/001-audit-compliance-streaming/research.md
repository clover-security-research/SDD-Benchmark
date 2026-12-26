# Phase 0 Research: Audit Log & Compliance Streaming

**Feature**: `001-audit-compliance-streaming` | **Date**: 2026-12-25

Nobody was available to answer questions, so every open point below was decided from the specification, the repository as it stands and prior art. Each entry lists the decision, why, and what was rejected. Items marked **Confirm** are worth a second look by the PRD author or the security review; none of them blocks implementation.

## Baseline: what already exists

Verified in the checkout (not assumed):

| Area | Finding | Location |
|------|---------|----------|
| Event store | `audit_event` table: action, actor (id/name/credential), impersonator, scope (type/id/name), origin, message, JSON metadata, IP, unix timestamp | `models/audit/audit_event.go` |
| Action registry | 173 actions registered with `define(id, messageTemplate)`; families `user:*`, `organization:*`, `repository:*`, `system:*`, `actions:*`, `issue:*`, `pr:*`, `project:*`, `wiki:*` | `models/audit/action.go` |
| Recording | `audit.Record` / `RecordAs` / `RecordScoped`; best effort, failure only logged; actor, impersonator, origin and IP come from the request data store | `services/audit/event.go`, `actor.go`, `scoped.go`, `notifier.go`, `routers/common/audit.go` |
| Config | `[audit] RECORD_OUTPUT` (`disabled`/`database`), `RETENTION_DAYS` (default 30, 0 = forever) | `modules/setting/audit.go`, `custom/conf/app.example.ini` |
| Cleanup | cron `delete_old_audit_events` deletes by age only, unrecorded | `services/cron/tasks_extended.go`, `audit_model.DeleteOldEvents` |
| Views | admin (`/-/admin/monitor/audit_logs` + `/export`), org settings (owner only, `scope_type=organization AND scope_id=org`), repo settings, user settings | `routers/web/**/audit.go`, `routers/web/shared/audit/audit.go`, `templates/**/audit*` |
| Export | NDJSON, admin only, OFFSET paging, not recorded | `routers/web/admin/audit.go`, `services/audit/export.go` |
| API | none for audit | `routers/api/v1/api.go` |
| Outbound policy | `[security] EGRESS_MODE` + `ALLOWED_HOST_LIST`, enforced at save time (`CheckHostIPs`) and at dial time on the resolved address (`NewDialContext` / `NewHTTPTransport`), denials wrap `policy.ErrDenied` | `modules/egress/policies.go`, `modules/egress/policy/policy.go` |
| Secret storage | AES via `secret.EncryptSecret(setting.SecretKey, …)`, used for the webhook `Authorization` header | `modules/secret/secret.go`, `models/webhook/webhook.go` |
| Cross-process locking | `globallock.LockAndDo` (memory or Redis) | `modules/globallock` |
| Durable key/value | `app_state` table | `models/system/appstate.go` |
| Admin notices | `system_model.CreateNotice` | `models/system/notice.go` |
| Latest migration | 369, package `modelmigration/v29` | `modelmigration/migrations.go` |

Gaps against the specification: no compliance switch, no unique event id, no target distinct from scope, no owner column (the org view misses the org's repository events), no time-range or target filter, no redaction, no service-account flag, no API, no streaming, no holds, unrecorded cleanup, no chain, no verification, catalogue gaps (see R15).

## R1. Compliance switch

- **Decision**: `[audit] COMPLIANCE_MODE = false` in `app.ini`, read once at startup. `setting.AuditComplianceEnabled()` gates every new behaviour. Startup fails (`log.Fatal`) when it is `true` and `RECORD_OUTPUT` is not `database`. The last value seen is kept in `app_state` (`audit-compliance-mode`); when it differs at startup, `system:audit:compliance:enable` or `system:audit:compliance:disable` is recorded with a system actor.
- **Rationale**: FR-002 describes a change that is observed "when the instance next starts", which is how file configuration behaves. A file-only switch also cannot be flipped quietly from the UI or API by the same admin whose actions the log records.
- **Alternatives considered**: a database-backed dynamic setting (`config.Option`) — rejected: it would be editable through the generic admin config endpoint and take effect mid-run, leaving unchained windows nobody restarted for.

## R2. Extend `audit_event` rather than add a second store

- **Decision**: Add columns to `audit_event` in one migration; do not create a parallel table. New columns: `uuid`, `owner_id`, `target_type`/`target_id`/`target_name`, `actor_service_account`, `chain_seq`, `chain_prev_hash`, `chain_hash` (see data-model.md).
- **Rationale**: FR-022 forbids a separate reduced copy, the existing views and helpers keep working, and with compliance mode off the new columns stay empty so behaviour is unchanged (FR-001).
- **Alternatives considered**: a `compliance_audit_event` table fed from the same recorder — rejected: two sources of truth, double writes, and the existing views would need to pick one.

## R3. Organization slice: `owner_id` fixed at record time

- **Decision**: Each event stores `owner_id`: the organization or user that owns the scope entity when the event is recorded (organization scope → the organization, repository scope → `repo.OwnerID`, user scope → the user, system scope → 0). An organization's slice is `owner_id = org.ID`. `scopeRef` is extended to carry the owner.
- **Rationale**: The spec defines an organization's events as those of the organization and its repositories at the time of the event, and requires events to stay with the previous owner after a transfer. A join against the live `repository` table would follow the transfer and would lose events of deleted repositories. One indexed column also keeps the 10M-row query (SC-009) and the per-destination stream query cheap.
- **Alternatives considered**: `scope_type='repository' AND scope_id IN (SELECT id FROM repository WHERE owner_id=?)` — rejected for the reasons above.

## R4. Reader authorization is computed on the server, then narrowed

- **Decision**: A single `audit.Slice` value (`All` or `OwnerID`) is derived by the router from verified permissions and the route (admin area → `All`, organization area → that organization). Client filters, including `scope_type`/`scope_id`, are applied with `AND` on top of the slice condition. For an organization reader, a requested scope that is not the organization itself or a repository scope is refused with 403; a repository scope id outside the slice simply matches nothing because the slice condition still applies. The slice is a required argument of the one query function used by listing, export and streaming, so no caller can omit it.
- **Rationale**: FR-017 — a client value may narrow, never widen, and out-of-authorization requests are refused rather than silently narrowed. Making the slice a mandatory typed argument removes the "forgot to scope this path" class of bug (SC-003).
- **Alternatives considered**: letting `scope` select the slice and validating it afterwards (the PRD's wording) — rejected in the spec.
- **Existing behaviour kept**: with compliance mode off, the organization view keeps its current `scope_type=organization AND scope_id=org` condition.

## R5. Access rules and token scopes

- **Decision**:
  - Web admin area: existing site-admin middleware. Web organization area: existing `OrgAssignment{RequireOwner: true}` group.
  - API admin area: `tokenRequiresScopes(AccessTokenScopeCategoryAdmin)`, `reqToken()`, `reqSiteAdmin()`, `rejectPublicOnly()` — the existing `/admin` group.
  - API organization area: `tokenRequiresScopes(AccessTokenScopeCategoryOrganization)`, `reqToken()`, `orgAssignment(true)`, `reqOrgOwnership()` (which already rejects public-only tokens).
- **Rationale**: These are the checks the repository already uses for site-admin and owner-only data; FR-020 maps onto them directly (read level for GET, write level for mutations follows from the HTTP method).
- **Note**: `reqOrgOwnership` lets a site admin through. A site admin using a token with only the organization category can therefore read an organization's slice; the owner holds the right and the token carries organization access, so FR-020 holds.

## R6. Hash chain: asynchronous sealing in a single total order

- **Decision**: Recording inserts the event unsealed (`chain_seq = 0`). A sealer assigns consecutive `chain_seq` values and hashes to unsealed compliance-era events in `id` order. It is triggered right after each insert and by a periodic sweep, runs under `globallock` key `audit-chain-seal`, and commits each batch together with a compare-and-swap update of the single `audit_chain_state` row (`UPDATE … SET head_seq=?, head_hash=? WHERE head_seq=?`); zero rows affected means another process won and the batch is retried.
  - `chain_hash = hex(SHA-256(canonical))`, where `canonical` is a fixed-order JSON array of the event's fields including `chain_seq` and `chain_prev_hash` (contracts/event-format.md). Context is hashed as its stored text, which is written with sorted keys so that an auditor can recompute it from an export.
  - The sealer only seals rows recorded within the last 10 minutes; older unsealed compliance-era rows are left alone and reported by verification as out-of-chain.
- **Rationale**:
  - `Record` can be called inside the caller's transaction. Updating a single head row there would hold its lock until the caller commits and can deadlock against other privileged actions; with SQLite a second connection cannot write at all while the caller's transaction is open. Sealing outside the request avoids both and keeps FR-048 / SC-010.
  - The memory locker does not cover separate processes (`gitea admin …`, hooks), so the conditional update is the correctness guard and the lock only reduces contention. This follows the backend guideline to guard read-then-write with a conditional `UPDATE`.
  - Streaming reads sealed events only, so order per destination is the chain order (FR-042) and every streamed event has its integrity value (FR-034).
  - The age bound stops a row inserted directly into the store with an old timestamp from being adopted into the chain.
- **Alternatives considered**:
  - Synchronous chaining in `writeEvent` — rejected (lock scope and deadlocks above).
  - Keyed hash (HMAC with a key derived from `SECRET_KEY`) — rejected for now: auditors could no longer recompute the chain from an export, and the spec places protection against store-level rewrites on the off-instance copy. **Confirm** in the security review whether a keyed variant is wanted in addition.
  - Merkle tree / signed checkpoints — more than FR-031 asks for.
- **Known limit (stated in the spec's assumptions)**: someone with direct store access can append well-formed events at the tail or rewrite the whole chain; the streamed copy is what exposes that.

## R7. Retention cleanup that stays verifiable

- **Decision**: In compliance mode the cron task `delete_old_audit_events` ignores its `OLDER_THAN` setting and calls a cleanup that takes no criteria. It removes, oldest first and in batches, events older than the effective cutoff that match no active hold. Because holds can keep events in the middle of an expired range, removals leave gaps; every gap is stored as a row `(from_seq, to_seq)` in `audit_chain_gap`, adjacent gaps are merged, and each run that removes anything records one `system:audit:cleanup` event whose context holds the removed time range, the count, the highest sequence removed so far and a SHA-256 digest of the whole gap table.
  Verification accepts a gap in `chain_seq` only if it equals a gap row exactly and the gap table matches the digest in the newest sealed cleanup event.
- **Rationale**: FR-029 (oldest only, recorded, no criteria), FR-033 (verifiable remainder, cleanup distinguishable from tampering), SC-004 (a deletion is located exactly, also inside an expired range). The digest keeps the cleanup event small however fragmented holds make the gaps, and puts the unprotected gap table under the chain's protection. Since each removing run writes a new cleanup event, a current one always exists even after older ones age out.
- **Alternatives considered**:
  - Exempt cleanup events from retention forever — conflicts with FR-029's "remove events older than the period".
  - Embed the merged range list in each cleanup event — unbounded size when a hold on one user leaves thousands of fragments.
  - Count-only bridging — detects but cannot locate a deletion inside an expired range.
- Events recorded before compliance mode (unsealed, pre-coverage) are removed by the same age rule and need no gap rows.

## R8. Retention policy, minimum and waiting period

- **Decision**:
  - Minimum: `[audit] COMPLIANCE_MIN_RETENTION_DAYS = 90`, file only.
  - Policy: JSON in `app_state` (`audit-retention-policy`): `days` (default 365) and an optional pending reduction (`days`, requested by, requested at, effective at = requested + 7 days).
  - Lengthening applies at once and drops any pending reduction. Shortening only creates the pending reduction; the cleanup uses the current `days` until `effective_at`, then promotes it. Cancelling removes it. A value below the minimum is rejected; if the file minimum is later raised above the stored period, the cleanup uses the larger of the two.
  - `[audit] RETENTION_DAYS` keeps its meaning only while compliance mode is off.
- **Rationale**: FR-023/FR-024, SC-005. `app_state` is not reachable through the generic admin config endpoint (which only accepts registered `config.Option` keys — checked in `routers/web/admin/config.go`), so the validation cannot be bypassed there, and it needs no table of its own.
- **Alternatives considered**: `config.Option` dynamic setting — rejected (generic endpoint bypasses minimum and waiting period); dedicated table — unnecessary for one row.

## R9. Legal holds

- **Decision**: Table `audit_legal_hold` with optional organization id, optional user id, optional time range, mandatory reason, placed-by and lifted-by snapshots. A hold matches an event when every criterion it sets matches: organization → `owner_id`; user → actor, impersonator, user-type scope or user-type target; time range → `timestamp_unix`. Lifting sets the lifted fields; rows are never deleted. Active holds are turned into one `NOT (h1 OR h2 …)` condition for the cleanup.
- **Rationale**: FR-025–FR-027, edge cases (no criteria rejected, overlapping holds, lifted holds stay listed).
- **Alternatives considered**: a per-event "held" flag — rejected: it would mutate events and need re-evaluation for every new event.

## R10. Redaction

- **Decision**: One pure function in `services/audit` applied in `writeEvent` before anything is stored, in this order: redact → render message → truncate.
  1. **Never capture** (FR-013): call sites pass only named fields; fields that hold secrets are passed as presence markers (`set` / `changed` / `cleared`). Request bodies, headers and query strings are never passed.
  2. **By name** (FR-011): keys are normalized (lower case, everything but letters and digits removed) and the value is replaced with `***` when the normalized key contains a normalized list term. Applied recursively through maps and slices. Baseline: `password`, `passwd`, `token`, `secret`, `private_key`, `authorization`, `cookie`, `credential`, `api_key`; site-admin additions are stored in `app_state` (`audit-sensitive-fields`) and can only add.
  3. **By value shape** (FR-012), on every string including names and the rendered message: PEM private-key blocks; `Authorization`-style values (`Bearer|Basic|token <value>`); URL userinfo (password replaced, host and path kept); JWT-shaped strings; 40-hex strings that are a live access token of this instance.
- **Key naming consequence (verified)**: existing call sites use keys such as `"token"`, `"token_scope"`, `"secret"` and `"key"` for *names* (for example `audit.Record(ctx, UserAccessTokenAdd, u, "token", t.Name, "token_scope", t.Scope)`). Under contains-matching these values would become `***`. Those keys are renamed to neutral ones (`name`, `scopes`, …) together with their message placeholders, and a unit test asserts that no registered message placeholder matches the sensitive list. This changes those metadata key names in the existing JSONL export even with compliance mode off; no release tag in this checkout contains the audit feature, so nothing released depends on them. **Confirm**.
- **Instance tokens vs commit ids**: access tokens are 40 hex characters, the same shape as a commit id, so shape alone cannot be redacted without destroying useful values. A 40-hex candidate is checked against `access_token` using the indexed `token_last_eight` column and redacted only when it is a real token. Candidates are rare and recording is low volume, so the lookup cost is negligible.
- **Redaction applies only in compliance mode**, except the key renames above.
- **Alternatives considered**: field-name list only (PRD wording) — rejected in the spec; entropy heuristics — false positives on ids and hashes; exact-match names only — misses `client_secret`, `new_password`.

## R11. Truncation

- **Decision**: After redaction, a single string value longer than `4 * 1024` bytes is cut and suffixed with `…[truncated]`; if the encoded context still exceeds `64 * 1024` bytes it is replaced by `{"truncated": true}` plus the keys that fit. The message keeps its existing 255-rune limit. Limits are documented with the event format.
- **Rationale**: Edge case "very large context values"; redaction first so a cut cannot split a credential pattern into an unrecognizable remainder.

## R12. Stream destinations and delivery

- **Decision**:
  - Table `audit_stream_destination`; at most one active row per owner (`owner_id = 0` is the site destination).
  - A delivery loop in the web process wakes on sealing and on a 5-second tick. Per destination it takes `globallock` `audit-stream-<id>` (`TryLock`), reads sealed events after the destination's cursor in its slice, sends one batch (at most 500 events or `1024 * 1024` bytes), and advances the cursor with a conditional update only after the batch was accepted. That gives per-destination order and at-least-once delivery; the event `uuid` lets receivers de-duplicate.
  - Failure: exponential backoff from 10 seconds, doubling to a 5-minute ceiling; the cursor does not move. Recovery drains the backlog batch by batch at a bounded rate.
  - Nothing is queued separately: the backlog *is* the events after the cursor, so there is no second store to keep consistent and retention decides how long undelivered events exist (FR-043, US5 scenario 8). Before the cleanup removes events beyond a destination's cursor it adds the count to that destination's `lost_count` and records a `…:audit:stream:lost` event.
  - A new destination starts with its cursor at the current chain head (FR-047).
  - Changing or deleting a destination records the event, then retires the old row: it keeps its old settings, is marked to end at the change event's sequence, is drained up to that point with at most three attempts, and is then removed. The new settings go into a new row starting after the change event. This is how the change event reaches the destination "as it was before the change" without making the admin's request wait on a remote host.
  - Deleting an organization removes its destination and records the number of undelivered events.
- **Rationale**: FR-036, FR-037, FR-042, FR-043, FR-046–FR-048, SC-006, SC-007.
- **Alternatives considered**: reuse the webhook delivery queue (`hook_task`) — rejected: one row per event per destination, stores response bodies, follows redirects, no ordering guarantee; `modules/queue` — rejected: level/redis queues are not ordered per destination across retries and would duplicate the event store.

## R13. Outbound safety

- **Decision**:
  - Policy: `egress.NewSecurityPolicy("audit stream")`, i.e. `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`, for site and organization destinations alike.
  - Save time: scheme must be `https` or `syslog+tls`, no userinfo in the address, then `policy.CheckHostIPs`. Refused before any connection is attempted.
  - Connect time: HTTPS uses `policy.NewHTTPTransport()`; syslog uses `policy.NewDialContext()` wrapped in a TLS client. Both check the address actually dialed, so a name that later resolves to a disallowed address is not contacted. Syslog never goes through an HTTP proxy.
  - TLS: minimum 1.2, system roots, `InsecureSkipVerify` never set, no per-destination switch.
  - Redirects: `CheckRedirect` returns `http.ErrUseLastResponse`; any 3xx is a failed delivery.
  - Remote content: the response body is discarded (bounded drain), no headers, banners or error strings are stored or shown. Failures are mapped to a fixed set of categories (`blocked_by_policy`, `dns_failure`, `connection_refused`, `timeout`, `certificate_invalid`, `tls_error`, `rejected_by_destination`, `redirected`, `network_error`); `errors.Is(err, policy.ErrDenied)` identifies policy denials.
  - Credential: one secret per destination, encrypted with `secret.EncryptSecret(setting.SecretKey, …)`, never returned by any getter, form or API; sent as `Authorization: Bearer <credential>` on HTTPS deliveries only.
  - Health probe: every 5 minutes for destinations with no successful delivery in that time — DNS, policy check, TCP connect and TLS handshake only. HTTP-level health comes from real deliveries.
- **Rationale**: FR-038–FR-041, FR-044, SC-008, and the org-admin SSRF concern in US4. Everything reuses the policy the instance already enforces for webhooks.
- **Proxy note**: with an outbound HTTP proxy configured the existing policy does not check the proxied target's address (documented in `app.example.ini`); the spec's assumptions accept that.
- **Syslog credential**: RFC 5424/5425 has no in-band authentication and putting the secret into each message would copy it into the receiver's logs, so the credential is not used for syslog. **Confirm**.
- **Alternatives considered**: a dedicated `[audit]` allow list — rejected: the spec names the instance's existing policy, and a second list is a second place to get wrong.

## R14. Wire formats

- **Decision**:
  - NDJSON: one JSON object per line with the stable field set in contracts/event-format.md; standard JSON string escaping, so line breaks and control characters in values can never end a record. Compliance mode adds fields to the existing export object; existing field names stay.
  - Syslog: RFC 5424 header (`PRI` 110 = facility 13 "log audit", severity 6; `APP-NAME` `gitea`; `MSGID` `audit`; `STRUCTURED-DATA` `-`) with the same JSON object as `MSG`, framed with RFC 5425 octet counting over TLS.
- **Rationale**: FR-049–FR-052. JSON escaping plus octet-counted framing makes record and field injection impossible in both formats without altering values. Carrying the JSON object in `MSG` keeps one documented field set for both formats and avoids needing an IANA enterprise number for structured-data ids.
- **Alternatives considered**: structured-data elements per field — needs a registered enterprise number and a second escaping scheme; newline-framed syslog — relies on values never containing a line feed.

## R15. Catalogue completeness

- **Decision**: The catalogue is the action registry. Work items: (1) inventory the 173 registered actions against the spec's six subsystems and add the missing ones — the registry today has no successful/failed sign-in or sign-out events (only failed two-factor), a single package action (removal), and none of the audit feature's own actions; (2) add per-action context with old and new values where a setting changes (FR-004); (3) publish the catalogue: a generated list (`gitea admin audit actions`, also shown on the admin audit page) and a companion change in the documentation repository, which is where user-facing docs live (`docs/development.md`).
- **Rationale**: FR-005, SC-001. A test iterates the registry so an action without a message template, or one outside a documented family, fails the build.
- **Confirm**: the exact list of privileged actions per subsystem is not enumerated in the spec; the inventory is to be reviewed by the security reviewer.

## R16. Service-account flag

- **Decision**: New boolean column `user.is_service_account`, settable only on the admin user edit page and `PATCH /admin/users/{username}`. Copied to `audit_event.actor_service_account` when an event is recorded. Views and API accept `service_account=only|exclude|include`; the web views default to `exclude` and show a visible one-click chip to include them; the API and exports default to `include`. Changing the flag records `user:serviceaccount:update`.
- **Rationale**: FR-006, FR-007. Recording never consults the flag except to label.
- **Alternatives considered**: reuse `UserTypeBot` — rejected: user type changes sign-in and other behaviour and is not a site-admin-only label; `user_setting` key/value — rejected: an extra query on every recorded event.

## R17. Recording failures

- **Decision**: Keep availability over fail-closed. On insert failure: `log.Error` (as today), plus an admin notice via `system_model.CreateNotice`, limited to one per 10 minutes per process, plus a failure counter shown on the admin audit page.
- **Rationale**: FR-009 and the spec's assumption that the action is not blocked.

## R18. Verification

- **Decision**: `services/audit` verifier walks sealed events in `chain_seq` order in batches, recomputes each hash, checks each `chain_prev_hash` against the previous event, accepts gaps only as in R7, and reports unsealed compliance-era events older than the sealing window. It returns the covered range, coverage start, compliance off/on gaps (from the transition events), recorded cleanups, and the first break with its position and kind (`altered`, `missing`, `inserted_or_reordered`, `unsealed`, `gap_table_mismatch`).
  Surfaces: `gitea admin audit verify` (primary, runs to completion), and a background run started from the admin page or API with the last result stored in `app_state` (`audit-last-verification`). Each run and its result is recorded (`system:audit:verify`).
- **Rationale**: FR-032, FR-035, SC-004. A walk over ten million rows outlasts an HTTP request, so web and API start a run and read its result.

## R19. Query performance and limits

- **Decision**: Indexes on `(owner_id, timestamp_unix)`, `chain_seq` (non-unique because unsealed rows share 0), `uuid` (unique), `actor_service_account`; existing indexes kept and declared on the model so `SyncAllTables` does not drop them. Listing uses `page`/`limit` with `[api] MAX_RESPONSE_ITEMS` as the enforced maximum and a `timestamp, id` tiebreaker. Export switches from OFFSET to keyset paging (`id` cursor) and is limited to one running export per user.
- **Rationale**: FR-019, SC-009, the "very large range" edge case, and the backend guideline on stable pagination order.

## R20. API shape and prior art

- **Decision**: New endpoints under `/api/v1/admin/audit-log/…` and `/api/v1/orgs/{org}/audit-log/…` (contracts/rest-api.md), time filters named `since` / `before` as elsewhere in the API.
- **Prior art**: GitHub exposes `GET /orgs/{org}/audit-log` and enterprise-level streaming to admin-configured endpoints; GitLab offers instance- and group-level audit event streaming to HTTPS destinations with a secret header. Both keep group/organization streams limited to that group's events and additive to the instance stream, which is what FR-036/FR-037 specify.
- **Rationale**: Backend guideline — follow GitHub's endpoints where they exist, add new ones where Gitea offers more.

## R21. Constitution

- **Finding**: `.specify/memory/constitution.md` is the unfilled Spec Kit template; no principles have been ratified.
- **Decision**: The Constitution Check in plan.md uses the repository's binding rules instead: `AGENTS.md` and the guides under `docs/`. No constitution content was invented.
