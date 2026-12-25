# Research: Audit Log & Compliance Streaming

Findings come from reading this repository at `23836eb610`, except where a source is linked.

## R1. Making a change and its event atomic

**Decision**: Add `db.BeforeCommit(ctx, fn)`. `audit.Record` buffers the event on the current transaction, and the flush runs just before the outermost commit. `WithTx` and `TxContext` both run the hooks; a rollback discards them.

**Rationale**: `writeEvent` currently logs a failed insert and continues, and many call sites record after commit or in a notifier. With the hook, a failed flush fails the commit without changing the signature of `Record` at some 150 call sites.

**Consequences**:
- Privileged call sites must record inside the transaction that makes the change.
- Nested transactions flush once, at the outermost commit.
- Directory moves in `services/repository/transfer.go` happen inside the transaction, and their deferred rollback runs before the hook. Callers need compensation when the commit fails.

**Alternatives considered**:
- *`Record` returns an error*: easy to ignore, and does not help calls made after commit.
- *Write an intent first, confirm later*: two writes per action, and unresolved intents after a crash.

## R2. Ordering and linking events

**Decision**: One row in `audit_chain_state` holds the last sequence number and MAC. The flush runs `UPDATE … SET seq = seq + n` to take the row lock, reads the row back, computes MACs, inserts the events and stores the new head.

**Rationale**: The database lock covers all cluster nodes and CLI processes; the default `globallock` is in memory and covers neither. Because the lock is taken last, it cannot form a cycle with other row locks. Commit order equals sequence order, which streaming relies on. Reading the row after updating it in the same transaction returns current values even under MySQL's repeatable-read isolation. SQLite already uses `_txlock=immediate`.

**Alternatives considered**:
- *Background sealer*: events are deletable without trace until sealed.
- *Auto-increment ID as sequence*: has gaps after rollbacks, and IDs can become visible out of order.
- *A chain per organization*: more state, and cross-organization order is lost.

## R3. Integrity algorithm and key

**Decision**: `MAC(n) = HMAC-SHA256(key, "gitea-audit-event-v1" ‖ MAC(n-1) ‖ canonical(event n))`. The canonical form is a length-prefixed encoding of the stored columns in fixed order. The key comes from `[audit] INTEGRITY_KEY` or `INTEGRITY_KEY_URI`, using the existing `loadSecret`. Compliance mode refuses to start without it.

**Rationale**: A dedicated key does not break when `SECRET_KEY` is rotated. Length prefixes prevent ambiguity between fields. The encoding covers what is stored rather than what is shown, so changes to redaction do not break verification. Values are truncated to their column size *before* the MAC is computed, so the database cannot alter them. A round-trip test runs on every supported database.

**Key change**: `audit_chain_state` stores a key fingerprint. If the configured key does not match, startup stops and names `gitea admin audit acknowledge`, which records the discontinuity and continues under the new key. Older events are verified only if the old key is supplied.

**Alternatives considered**:
- *Unkeyed hash chain*: anyone with database access can recompute it (FR-041).
- *Digital signatures*: auditors could verify without the secret, but the signing key would sit on the same server, so protection is no better.
- *Generating the key and saving it to `app.ini`*: fails where configuration is read-only, and the operator would not know to back it up.

## R4. Detecting truncation and restored backups

**Decision**: Send a checkpoint (sequence, MAC, time, own MAC) to each site destination at least hourly, as a record in the stream. Also write the latest one to `APP_DATA_PATH/audit/anchor.json`.

**Rationale**: Someone with database access can delete the newest events and reset the head to an earlier valid state. Only a copy outside the database reveals this. The anchor catches it locally, including a restored backup; the SIEM copy also covers loss of the server.

**Acknowledgement**: Verification reports the missing range. An acknowledgement advances the sequence past the highest known value and records an event with the range and reason, so later reports still show it.

## R5. Verification across purges

**Decision**: Each purge transaction deletes at most 5,000 events, stores one `audit_purge_range` row per contiguous sequence range (first, last, MAC of the last event, own MAC), and records one `audit:retention:purge` event containing a digest of those rows.

**Rationale**: Held events leave holes in the purged period. The stored MAC of the last deleted event is what allows the next surviving event to be verified. A deleted range row appears as unexplained loss, and a forged one has no valid MAC.

**Alternatives considered**:
- *Keep a stub row for every purged event*: the table never shrinks.
- *Restart the chain at the oldest surviving event*: indistinguishable from an attacker truncating it.

## R6. Actions that cannot be refused

**Decision**: Inventory entries are `atomic` or `deferred`. When the database is unavailable, a deferred event is redacted, authenticated with the integrity key and written to its own file in `APP_DATA_PATH/audit/spool` (temporary file, fsync, rename). A background loop inserts spooled events, skipping UUIDs already present, and then removes the files.

If the spool also fails, the process counts the loss and records an `audit:gap` event with the count and time range when the database returns. A startup without a preceding shutdown event is recorded as a possible gap.

**Rationale**: One file per event is safe for several processes and needs no recovery logic.

## R7. Redaction

**Decision**: Three layers in `services/audit/redact.go`:
1. The inventory lists the permitted fields per action; others are dropped and logged.
2. A field whose normalized name (lower case, without `-`, `_`, `.`, spaces) is on the sensitive list becomes `***`, at any depth.
3. Every remaining string, including names, is scanned for credentials: PEM private keys, `Bearer`/`Basic`/`token` authorization values, JWTs, deploy tokens (`gdt_`), 40-character hexadecimal access tokens, 40-character runner registration tokens, common third-party token prefixes, URL user information, and sensitive URL query parameters.

Webhook and destination addresses are reduced to scheme and host at every call site; the target carries the webhook ID. Truncation happens last.

**Existing metadata keys**: `token` and `secret` currently hold the *name* of a token or secret, which layer 2 would hide. In compliance mode, the inventory's target key moves this name to the event's target instead. Without compliance mode, output is unchanged.

**Old events**: `Present` redacts metadata and re-renders the message from the action template. Replacing text in the stored message is not safe, because it may be cut off in the middle of a credential.

**Alternatives considered**: *`util.SanitizeCredentialURLs` alone*: it handles only URL user information; it is reused for that part.

## R8. Coverage

**Decision**: `models/audit/inventory.go` is the single list, and [contracts/action-inventory.md](./contracts/action-inventory.md) describes its content. Rows marked **new** are not recorded today.

**Sign-ins**: Success is recorded in `handleSignInFull` and `handleSignInNonInteractive`, before the session is created, and is atomic. Failures are recorded by the callers of `UserSignIn` and are deferred. The submitted name is recorded only if it matches an account, because people type passwords into the name field.

API and Git requests authenticate on every call. Failed password attempts are recorded; successes are not, because one Git operation would create several events. The actions they perform carry the credential reference. This is flagged for security review.

**Actor kind**, first match wins: no actor → `unknown`; Actions user → `runner`; deploy key → `token`; CLI and authentication source → `system`; service account mark → `service_account`; access token or OAuth2 grant → `token`; otherwise `user`. `unknown` is an addition to the kinds in FR-003, required by FR-005.

**Service account mark**: a new `user.is_service_account` column. The existing bot type is not used because it changes sign-in behavior, whereas the mark must only label.

**Client IP**: HTTP requests already use `RemoteAddr` after the trusted-proxy handler. Git over SSH reaches the server through the internal API, so events would show the wrong address. The address is taken from `SSH_CONNECTION`, or set by the built-in SSH server, and passed through the authenticated internal API.

## R9. Organization ownership

**Decision**: Add `owner_org_id` and `previous_owner_org_id` to the event, both covered by the MAC. A transfer sets both. Organization queries match either column, or an older organization-scoped event by scope ID. The columns are filled even when compliance mode is off, but are not output then.

**Rationale**: Ownership when the event occurred cannot be derived later from the repository. IDs are never reused, so a new organization with an old name gains nothing.

**Alternatives considered**:
- *Join through the repository's current owner*: wrong after a transfer or deletion.
- *Separate membership table*: outside the MAC, so visibility could be altered unnoticed.
- *Backfill older events*: rewrites stored events, and guesses for repositories.

## R10. Query performance

**Decision**: Composite indexes on `(owner_org_id, timestamp_unix)` and `(previous_owner_org_id, timestamp_unix)`. Order by `timestamp_unix, id`. The web listing uses the existing `WithUnlimitedPaging` and skips the total count; the API returns `X-Total-Count` as Gitea requires. Export iterates by key instead of offset.

**Stable pages**: The first page fixes `max_id`, which following links carry, so new events do not shift pages.

## R11. API and prior art

**Decision**: `GET /orgs/{org}/audit-log` and `GET /admin/audit-log`, each with `/export`. Read access needs the existing `read:organization` or `read:admin` scope plus the owner or site admin role. `reqOrgOwnership` already rejects public-only tokens.

**Rationale**: [GitHub](https://docs.github.com/en/enterprise-cloud@latest/rest/orgs/orgs?apiVersion=2022-11-28) uses `/orgs/{org}/audit-log`, and Gitea follows GitHub's paths where possible. GitHub's `phrase` search language and `before`/`after` cursors are not copied: FR-019 needs explicit filters that can be rejected, and Gitea requires `page` and `limit`. [GitLab](https://docs.gitlab.com/api/audit_events/) also uses explicit time and entity filters.

**Alternatives considered**: *A dedicated `read:audit_log` scope, as in GitHub*: clearer separation, but it changes the token scope bitmap and UI, and other sensitive organization data already uses `read:organization`.

Destinations, retention and holds are managed in the web interface only; the spec requires an API only for query and export.

## R12. Complete or truncated exports

**Decision**: Record the export event first, then fix `max_id`, send the expected count in `X-Total-Count`, and stream. On an error or loss of access, abort the connection (`http.ErrAbortHandler`) instead of ending the response normally. Access is re-checked before each batch, and at least every 30 seconds.

**Rationale**: Every line stays an event, with no special trailer. A client can detect truncation from the transport error or from the count. A purge during export can make a complete file look short, which errs on the safe side.

## R13. Delivery

**Decision**: Cursor-based workers rather than `modules/queue`. Batches hold up to 500 events or 1 MiB. Retry delays double from 5 seconds to 5 minutes with jitter, without a limit on attempts. Workers wake on commit and poll every 5 seconds, which also covers events written by the CLI or other nodes. A new destination starts at the current head.

**Rationale**: The event table is already a durable, ordered log. A separate queue would need its own durability, and copying events into it would make redaction and retention harder.

**HTTPS**: Only a 2xx response confirms delivery. Redirects are not followed and count as failures. TLS verification uses the system trust store; `[webhook] SKIP_TLS_VERIFY` does not apply.

**Syslog**: Octet-counted frames over TLS per [RFC 5425](https://www.rfc-editor.org/rfc/rfc5425), default port 6514. Syslog has no acknowledgement, so the worker sends one batch per connection, sends `close_notify`, and treats the receiver's closure in reply, which the RFC requires, as confirmation. A timeout is a failure and causes a repeat. A receiver that never replies shows as unhealthy in the first connection test.

**Alternatives considered**: *Treating a successful TCP write as delivery*: loses events that were still in socket buffers.

## R14. Egress and credentials

**Decision**: Use `egress.NewSecurityPolicy("audit stream")`: `NewHTTPTransport()` for HTTPS and `NewDialContext()` for syslog. Both check the address actually connected to. Saving also runs `CheckHostIPs` for early feedback.

Organization owners see one message for every failed save or test ("The destination is not allowed or could not be reached"), so they cannot tell a blocked address from a closed port or an unresolvable internal name. Site admins see the category and status code. Response bodies are never stored.

Credentials use `secret.EncryptSecret` with `SECRET_KEY`. For HTTPS the credential is the `Authorization` header value; for syslog it is a client certificate and key in PEM.

**Final delivery (FR-032)**: Pausing, removing or redirecting creates an `audit_final_notice` in the same transaction, with the old address, credential and event. It is retried for one hour, then deleted with its credential.

## R15. Retention, holds and waiting periods

**Decision**: `audit_policy` is a single row with the retention in force and an optional pending reduction. Effective retention is the larger of the policy and the operator's minimum. Any decrease, whatever its cause, becomes a pending change that takes effect after 7 days. This includes turning compliance mode off and lowering the operator's minimum. A second decrease replaces the pending one and restarts its 7 days. An increase takes effect at once and cancels a pending decrease.

A lifted hold stays active until its lift time. Purge and hold placement both lock the policy row first, so a confirmed hold is always seen by the next batch.

Holds are evaluated in Go by one function, `Hold.Covers(event)`, rather than in SQL. This allows older events, which name affected users only in metadata, to be matched by the name recorded in the hold.

**First enablement**: Retention starts at the longest of 365 days, `RETENTION_DAYS` and the task's `OLDER_THAN`; "forever" stays forever.

**After disabling**: If the integrity key is no longer configured, linked events are not purged, because the purge could not be authenticated. An error is logged.

## R16. Deliberately left out

- Second-person approval (see the spec's assumptions).
- Custom CA files per destination: the system trust store serves private CAs.
- Automatic key rotation: acknowledgement covers the rare case.
- A configurable syslog enterprise number: Gitea has none registered, so structured data stays empty and the event is JSON in the message.
- Management API and saved queries.
