# Research: Audit Log & Compliance Streaming

All Technical Context unknowns are resolved here. Paths are relative to the repository root. "Off" and "on" refer to `[audit] COMPLIANCE`.

## R1. Refusing actions that cannot be recorded (FR-005)

**Finding**: `audit.Record*` returns nothing and is called from about 190 places, almost always after the change has committed. Notifier-based events (repository create, rename, transfer, issue and comment events, package delete and others) also run after commit. `writeEvent` logs an insert failure and carries on.

**Decision**: Two helpers in `services/audit`, chosen by the kind of side effect.

1. `audit.WithTx(ctx, fn)` for actions whose source of truth is the database.
   - On: runs `fn` in `db.WithTx`. `Record*` inserts through the same transaction. A failed insert is remembered in the context, so `WithTx` rolls back and returns `ErrAuditUnavailable`.
   - Off: buffers events and writes them after `fn` succeeds, best effort, which is today's behavior. This also avoids a failed insert poisoning a PostgreSQL transaction.
   - `Record*` keeps its signature. Only the surrounding function changes at each call site.
2. `audit.WithIntent(ctx, action, scope, fn, metadata...)` for actions with an effect the database cannot roll back: git ref changes, wiki commits, pull request merges.
   - An `audit_intent` row commits first; if that fails, `fn` never runs.
   - On success, one transaction inserts the event and deletes the intent. If `fn` fails, the intent is deleted.
   - If the process dies or the database fails in between, a reconciler turns the expired intent into one event with `outcome: "unknown"`.
   - For Git pushes, the pre-receive hook writes the intents and post-receive completes them, matched by repository, ref, old and new commit ID.

Notifier events move into the service functions that make the change, using these helpers. The audit notifier is removed once empty.

HTTP handlers map `ErrAuditUnavailable` to 503 with a clear message.

**Enforcement**: on, `Record*` called outside both helpers is allowed only for actions registered as after-the-fact (R9). Otherwise it calls `setting.PanicInDevOrTesting`, so a missed call site fails the test suite instead of silently failing open.

**Alternatives considered**
- *Change `Record` to return an error*: touches every call site and still cannot undo a committed change.
- *Intent rows everywhere*: two extra writes per action, against the 10% limit in SC-011.
- *Check audit health before acting*: leaves a gap between the check and the write.

**Constraint**: SQLite uses `_txlock=immediate`, so an intent must be written outside any open transaction or it deadlocks against itself.

## R2. Tamper-evident chain (FR-032, FR-033)

**Decision**: Two HMAC-SHA-256 values per event, with separate subkeys derived by HKDF.

- `record_mac`, computed by the process that records the event, covers every immutable column in a versioned, length-prefixed encoding.
- `chain_mac = HMAC(chain key, seq ‖ previous chain_mac ‖ record_mac ‖ flags)`, assigned by a **sequencer** that runs about once a second in the web process.

The sequencer numbers rows with `seq = 0` in `id` order, in one short transaction that begins by updating the single `audit_chain_state` row. That update is the row lock serializing the sequencer, cleanup and hold changes across processes on every supported database. User requests never take it.

The sequencer checks `record_mac` and UUID uniqueness before linking. A row inserted directly into the store is linked but flagged `intake_invalid`, reported by verification and alerted. It is never quietly accepted.

**Rationale**: Linking inside the user's transaction would serialize every privileged action on one row for as long as the longest transaction, and invite deadlocks. Auto-increment IDs cannot serve as the sequence, because rollbacks leave gaps and commits can become visible out of order.

**Known limit**: a row deleted directly from the store in the second or so before it is sequenced is not detectable. Pending rows older than one minute raise an alert.

**Column notes**: `seq` has a non-unique index with 0 meaning pending, because MSSQL allows only one NULL in a unique index. Duplicates are found by verification.

**Alternatives considered**: unkeyed hash chain (can be recomputed, rejected by the spec); Merkle tree (no need for inclusion proofs); signatures (nobody outside needs to verify without the key).

## R3. Integrity key

**Decision**: `[audit] INTEGRITY_KEY`, or `INTEGRITY_KEY_URI` for a file, loaded with the existing `loadSecret`. If neither is set when compliance mode first starts, the web process generates one and saves it to `app.ini`, as `INTERNAL_TOKEN` does today. If it cannot be saved, startup fails with an explanation.

A fingerprint is kept in `audit_chain_state`. A different key stops startup, because otherwise one misconfigured node would make the whole log look tampered with. All nodes must share the key.

`SECRET_KEY` is not reused: it encrypts data in the same store, and the two should be able to have different custodians.

**Limit**: replacing the key is not supported in 1.29. The documentation must tell operators to back it up.

## R4. Retention removals inside a chain (FR-035)

**Finding**: holds make removal non-contiguous, so "the chain starts later" is not enough.

**Decision**: each cleanup batch writes one `audit_purge_range` row per contiguous run of removed sequence numbers, with the chain value before and at the end of the run, authenticated by the integrity key. Verification crosses a gap only through a valid range. Any other gap is tampering.

Cleanup batches of up to 1,000 rows each start by locking the state row, then read holds and policy, then delete. A hold placed during a run is therefore honored from the next batch, and is in force once its save succeeds. One event per run reports count, range and policy. A run interrupted by a restart is reported at the next start, from ranges not yet reported.

Someone with database access could delete a hold row and let the cleanup do the rest. The state row therefore also stores a keyed digest of all holds and retention rows. Cleanup refuses to run, and alerts, when it does not match. The digest is itself part of the authenticated state, so an older one cannot be put back without also rolling back the chain, which a checkpoint reveals.

## R5. Checkpoints (FR-034)

**Decision**: a checkpoint is an ordinary event, `system:audit:checkpoint`, holding the sequence number and chain value. It is recorded hourly if any other event was recorded since the last one. It needs no separate delivery path.

Events sent to instance destinations also carry `sequence` and `mac`, so any received event can serve as a checkpoint. Organization outputs omit both, because sequence numbers would reveal activity elsewhere on the instance (SC-003).

## R6. Streaming (FR-019 to FR-026)

**Decision**: each destination stores a cursor, the last delivered `seq`. A worker reads the next batch from `audit_event`, sends it, and advances the cursor on success. The audit table is the queue.

- **Durability**: events stay available across restarts and outages of any length within retention, with no copy per destination and no dependence on `modules/queue`, whose contents an admin can clear from the queue page.
- **Isolation**: one goroutine per enabled destination, at most 5 destinations per owner, 30-second timeout.
- **Several nodes**: `globallock.TryLockAndDo` per destination. If the lock fails to exclude, the result is a duplicate, which receivers can recognize by `id`.
- **Batches**: up to 500 events or 1 MiB. HTTP 413 halves the batch.
- **Retry**: exponential from 5 seconds to 5 minutes with jitter, without a limit.
- **Re-enabling** continues from the stored cursor. Otherwise an admin could disable the stream, act, and enable it again unseen.
- **Change, disable, delete**: the transaction that records the change also copies the old configuration into a short-lived draining row that sends only that event. After 10 minutes of failure the draining row is dropped and the failure recorded.

**HTTPS**: `POST`, `application/x-ndjson`, any 2xx is success. Redirects are not followed and count as failures, which satisfies both the network policy and credential rules without special cases.

**Syslog**: RFC 5424 over TLS with RFC 5425 octet counting. The message is the event as ASCII-only JSON, so no value can break framing or need a byte-order mark. Structured data stays empty, because Gitea has no registered enterprise number. Syslog has no acknowledgement; after each batch the sender closes its TLS write side and waits up to 10 seconds for the peer's close. A connection error means the batch is resent. A silent peer is accepted as delivered, because resending would never end. The documentation recommends HTTPS where confirmed delivery matters.

**Prior art**: [GitLab](https://docs.gitlab.com/administration/compliance/audit_event_streaming/) has separate instance and group destinations, custom headers, and may send an event twice with an `id` for deduplication. [GitHub](https://docs.github.com/en/enterprise-server@3.22/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) checks each stream every 24 hours, and drops events if a misconfigured stream is not fixed within six days. Here, events are kept until retention, as the spec requires.

**Alternatives considered**: reusing webhooks (one attempt only, per-event payloads, response bodies stored and shown to owners); one queue row per event and destination (multiplies writes).

## R7. Outbound policy and credentials (FR-023 to FR-025)

**Decision**: use `egress.NewSecurityPolicy("audit")`, governed by `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`.

- HTTPS uses `NewHTTPTransport()`; syslog uses `NewDialContext()` with TLS on top. Both check the address actually connected to, so DNS rebinding cannot bypass them.
- Saving also calls `CheckHostIPs` for early feedback. Syslog addresses must name a port, because the policy assumes port 80 otherwise.
- `InsecureSkipVerify` is never set and there is no option for it. Private certificate authorities go in the system trust store.
- Policy errors contain resolved addresses. They are shown to site admins only. Org admins see one of `blocked_by_policy`, `connection_failed`, `tls_failed`, `auth_rejected`, `receiver_error`, `timeout`.

Syslog always connects directly and never through the configured HTTP proxy, so the policy applies to it in full.

**Credentials**: one header name and value (HTTPS), and an optional client certificate and key (both types). They are encrypted with `secret.EncryptSecret(setting.SecretKey, …)` like webhook authorization headers. Responses state only which are set. A changed scheme, host or port without re-entered credentials is rejected.

**Probe**: a TLS connection without credentials every 5 minutes, skipped if a delivery succeeded in that time. The **Test** button sends a synthetic event with credentials.

## R8. Redaction (FR-008 to FR-011)

**Decision**: in `buildEvent`, before the message is rendered and before size limits, only when on:

1. Mask values whose normalized key (lowercase, without `_`, `-`, `.` and spaces) contains a sensitive entry, at any depth. Built-in entries are constants; instance and organization additions come from `audit_redaction_field`. Existing events use keys such as `token` and `secret` for the *name* of a token or secret, and FR-037 keeps their meaning. A top-level key that is a placeholder in its own action's message template is therefore exempt from the built-in entries, but not from additions, and its value still goes through rule 3.
2. Reduce webhook addresses to scheme and host, plus `webhook_id`, because services such as Slack put the credential in the path. Strip user info, query and fragment from mirror addresses.
3. Replace recognized credentials in any string, including names: URL user info, `Authorization`-style values, PEM private keys, JWTs, Gitea OAuth2 secrets and codes (`gto_`, `gta_`), well-known vendor prefixes, and any standalone run of 40 or more hexadecimal characters.

**Finding**: Gitea access tokens are 40 hexadecimal characters, the same shape as a commit ID. Rule 3 therefore masks both, except in fields declared to hold Git object IDs or key fingerprints. Masking an unexpected commit ID is harmless; storing a token is not. Runner registration tokens are 40 alphanumeric characters without a prefix and are matched the same way when they mix letters and digits.

`util.SanitizeCredentialURLs` is not used directly: it writes `(masked)`, while the spec requires `***`.

**Size limits**: strings over 1,024 characters and metadata over 32 KiB are cut and marked with `_shortened: true`. Control characters and invalid UTF-8 are escaped, since PostgreSQL rejects NUL and would otherwise refuse the action.

## R9. Actions that cannot be refused, and gaps

**Decision**: failed sign-ins, startup, shutdown, impersonation exit, checkpoints and cleanup summaries are registered as after-the-fact. If their insert fails, a counter per action with first and last time is kept in memory and in a small file under `APP_DATA_PATH`, so it survives a restart during a database outage. The first successful write afterwards records `system:audit:gap` and alerts site admins.

Failed sign-ins are recorded in `services/auth.UserSignIn`, where the account is known to exist, for wrong passwords and prohibited accounts but not for internal errors. An unknown name is not recorded at all. There is no rate limit on these events, because dropping them would break SC-001.

## R10. Organization ownership at event time (FR-014)

**Finding**: events store only the affected entity. A repository event has no owner ID, and joining to `repository` would give today's owner.

**Decision**: `owner_org_id` and `related_org_id` are stored on the event, covered by the MAC. The second is used only by completed transfers. Access checks use organization IDs, so a reused name gives no access.

Events from before activation get an owner only where it is certain: events on an organization itself. All others, including repository events, stay at 0 and are visible to site admins only, since the repository may have moved.

## R11. Targets and actor types

**Decision**: add `target_type`, `target_id`, `target_name`. The target defaults to the scope; call sites that act on a person, such as adding a team member, name that user. This is what makes a hold on a user cover events about them. The existing `scope` field keeps its meaning. A target filter matches the target or the scope.

`actor_type` is one of `user`, `service_account`, `actions`, `deploy_key`, `system`, `unknown`. The service-account mark is a boolean on `user`, separate from the bot type, since either kind of account may be automation.

## R12. Query, pagination and export (FR-015, FR-016, SC-005)

**Decision**: keyset pagination on `seq`, with the UUID of the boundary event as the opaque cursor (`before`, `after`) and a `Link` header. The cursor is resolved within the caller's scope.

This departs from the repository rule of `page` plus `X-Total-Count` for lists. Page numbers shift when events arrive, violating FR-015, and counting matches among 10 million rows would endanger SC-005.

**Export**: ascending by `seq`, up to the highest value at the start. `X-Total-Count` is sent, as the current export does. A failure part-way aborts the connection with `http.ErrAbortHandler`, so browsers and `curl` report a failed download. Today's export ends normally in that case and looks complete. The recovery middleware currently turns every panic into an error page and must re-raise this one value.

Exports are recorded before the first byte is sent.

**Performance**: composite indexes `(owner_org_id, seq)`, `(related_org_id, seq)`, `(target_type, target_id)`, `(actor_id, seq)`. A benchmark with 10 million rows on PostgreSQL and MySQL is part of the work. If the `OR` between owner and related organization misses 2 seconds, it is split into two indexed queries merged in Go.

**Measured** with 10 million rows: a time range in the past and an actor without recent events took more than 3 seconds on PostgreSQL, because it read the log backwards. `OR` conditions are therefore split, and a time range is first turned into a range of `seq` with an index on `(timestamp_unix, seq)`.

## R13. Retention changes and holds (FR-027 to FR-030)

**Decision**: retention is an append-only list of changes, each with an effective time. The current age is the latest effective one. Holds are immutable apart from lifting; narrowing means placing a new hold and lifting the old one. The 7-day delay is a constant. The minimum, `[audit] MIN_RETENTION_DAYS`, is configuration only.

On first activation the starting age is an explicitly set `RETENTION_DAYS` (raised to the minimum if lower, `0` keeps meaning forever), otherwise 365. After that the stored policy applies and `RETENTION_DAYS` is ignored.

Pending changes are shown on the Audit page from the policy tables, as well as by email and system notice, because an admin can delete notices and mail may be disabled.

The existing `delete_old_audit_events` task runs the new cleanup when compliance mode is on. Its `OLDER_THAN` is ignored then. When off, it works as today, except that it does nothing while holds exist.

## R14. Turning the mode on and off (FR-038, FR-039)

**Decision**: activation runs at startup before the server listens, in resumable batches with progress in the log: assign UUIDs, redact, mark as `predates_integrity`, sequence. Running it in the background would either delay streaming of new events or put old events after new ones. Volumes are modest, since the current default keeps 30 days.

Turning it off is recorded at the next start, sequenced, and sent to instance destinations through draining rows. If the integrity key was removed too, the event is recorded without protection. The chain resumes when the mode is turned on again; events from the interval are marked as predating protection. Cleanup while off still writes purge ranges for sequenced events, otherwise turning the mode back on would report tampering.

`COMPLIANCE = true` implies `RECORD_OUTPUT = database`.

## R15. Verification (FR-035)

**Decision**: a background job with a stored result, since 10 million events take minutes and would outlast an HTTP request. It reads events first and purge ranges second for each batch, so a cleanup running at the same time cannot cause a false alarm.

An external checkpoint whose event was removed by retention can only be confirmed when it is the end of a removed range. Otherwise the result says it can no longer be checked.

## R16. Usage figures (FR-040)

**Decision**: `audit_daily_stat` holds one counter per day and metric: events, delivered, failed attempts, queries. The sequencer counts events as it numbers them, so no large `COUNT` is needed. Shares under retention and hold are calculated once a day by the cleanup task.

## R17. Dependencies

**Decision**: none added. HMAC, HKDF and TLS are in the standard library, UUIDs are already used, and RFC 5424 formatting is small. `log/syslog` supports neither TLS nor RFC 5424.

## R18. Completeness of the record (FR-002, FR-007)

**Finding**: a review of web, API, private API, package, runner, cron and command-line entry points found about 50 privileged actions without an event, several events with only the new value, and three attributed wrongly. They are listed in [contracts/event-inventory.md](contracts/event-inventory.md).

Some recorded actions also lose their event on an error path. Deleting a user, for example, returns early when rewriting the SSH key file fails, although the user is already gone. Recording inside the transaction (R1) fixes this class of problem.

**Decision**

- New actions are registered as compliance-only and skipped when off, so that existing behavior does not change (FR-038). Attribution fixes and added metadata follow the same rule.
- Changed settings carry `changes: {"<field>": {"old": …, "new": …}}`. Existing metadata keys stay beside it.
- The inventory is published as `docs/audit-events.md`. A unit test compares it with `AllActions()`, so a new action cannot be added without documenting it.
- Branch deletion and force pushes are recorded, because they destroy content. Ordinary pushes and OAuth2 token refreshes are not; reuse of a revoked refresh token is.

**Alternatives considered**: a middleware recording every state-changing request. It cannot see old values, misses cron, command line and Git, and would record request bodies containing secrets.

## Security review (T110)

Every row of the Security Design table in plan.md was checked against the code. Fixed as a result:

- A forged purge range could satisfy an external checkpoint. Verification now authenticates the range or event at the checkpoint, and reports a checkpoint beyond the end of the chain as missing.
- `policy_mac` could be reset or restored from before a hold. It is now covered by `state_mac`.
- Resetting `compliance_active` let forged rows in as existing events. Activation now records `system:audit:tamper` and alerts unless the log proves that Gitea switched the mode off with its key. An admin who removes the key while switching off sees this alert too.
- Organization owners could pile up connections by changing a destination in a loop, and add any number of sensitive fields. Both are limited now, to 10 waiting changes and 100 fields.
- A sensitive field named `field` hid which fields were added.
- A private organization returned 403 instead of 404 to people who cannot see it.

Open for the security review in Q1:

1. **Owners can mask details of their own events, also for site admins.** A field like `webhook` masks the address of webhooks added later. Actor, action, scope and time stay, and so does the event that added the field. FR-011 permits this. Decide whether additions of an organization should apply to instance outputs.
2. **HTTP proxies resolve names themselves.** If `[proxy]` applies to a destination, only its name is checked, so the proxy must refuse internal addresses. The documentation says so.
3. **Rolling back the whole database** to an earlier backup looks consistent from inside. Only a checkpoint kept elsewhere reveals it.

## Benchmark results (T108)

For the pull request description. Measured on a shared 192-core machine under heavy load, so differences below about 20% are noise.

| First page of 10 million events | PostgreSQL 14 | MySQL 8.4 |
|---|---|---|
| Time range, before splitting the query (R12) | 3.07 s | 24.4 s |
| Whole organization, before | | 35.4 s |
| Time range | 0.02 s | 0.10 s |
| Target | 0.22 s | 0.21 s |
| Organization and time range | 0.14 s | 0.11 s |
| Whole organization, all filters | 0.16 s | 1.40 s |
| Every other filter | ≤ 0.31 s | < 0.03 s |

All are within the 2 seconds of SC-005.

SC-011, changing the visibility of a repository on PostgreSQL, 7 to 8 alternating rounds of 200 actions:

| | Median | Fastest round |
|---|---|---|
| Before this change | 12.8 ms | 9.8 ms |
| Compliance mode off | 15.2 ms | 10.2 ms |
| Compliance mode on | 11.8 ms | 10.0 ms |

The fastest rounds are the least disturbed ones. They show 2% more time with the mode on, below the 10% of SC-011. The event joins the transaction of the change, which saves a commit.
