# Research: Audit Log & Compliance Streaming

Findings come from reading this checkout and from the GitHub and GitLab documentation. Every unknown in the plan's Technical Context is resolved here.

## Baseline: what the repository does today

| Fact | Where | Consequence |
|------|-------|-------------|
| Events are written best-effort. A failed insert is only logged. | `services/audit/event.go` `writeEvent` | Violates FR-011 in compliance mode |
| Almost every call site records *after* its transaction has committed, and about half are in routers | ~190 `audit.Record*` calls in ~80 files | Call sites must move inside transactions (R1, R2) |
| Webhook and mirror addresses are stored as submitted, in both `Metadata` and `Message` | `routers/api/v1/utils/hook.go`, `services/mirror/*` | Legacy messages can contain credentials (R5) |
| Organization view matches `scope_type=organization` only, so repository events are missing | `routers/web/org/setting/audit.go` | Needs a recorded owning organization (R4) |
| Paging and export use offsets | `routers/web/admin/audit.go` | New or purged rows can shift pages (R6) |
| `event.id` has insert order, not commit order, when transactions overlap | autoincrement | Cannot be a safe delivery cursor (R3) |
| Cleanup uses `OLDER_THAN`, which the cron section can override, and is not registered when recording is off | `services/cron/tasks_extended.go` | Must change for FR-001 and FR-047 (R8) |
| Outbound policy checks the resolved address at dial time | `modules/egress`, `egress.NewSecurityPolicy` | Reuse as is (R7) |
| Client IP already honors only trusted proxies, and SSH-originated internal calls forward `SSH_CONNECTION` as `X-Real-IP` | `routers/common/middleware.go`, `modules/private/internal.go` | FR-010 is met; add tests only |
| No sign-in success, sign-in failure or sign-out events | `routers/web/auth`, `services/auth` | New actions (R10) |

## R1. Refusing actions whose event cannot be recorded

**Decision**: Add generic `db.BeforeCommit(ctx, fn)` and `db.AfterCommit(ctx, fn)` hooks to `models/db`, tied to the outermost transaction.

- **Compliance mode, inside a transaction**: `audit.Record` builds and redacts the event, then queues it. One before-commit hook writes all queued events and extends the chain. If it fails, the whole transaction rolls back and the caller gets the error.
- **Compliance mode off**: the event is written by an after-commit hook, best-effort, exactly as today. Moving a call site into a transaction therefore does not change behavior when the mode is off.
- **Compliance mode, outside a transaction**: the event is written in its own transaction. If that fails, it goes to the spool (R2).

`TxContext` returns the raw session as its `Committer` today. It needs a small wrapper so the six existing callers also run the hooks.

Some functions do filesystem work inside a transaction, such as the directory rename in `transferOwnership`. A failure at commit would leave the files moved. These functions call `audit.Flush(ctx)` as their last database step before touching the filesystem, so a recording failure is found first. `transferOwnership` runs a few statements after the rename today; they must move ahead of it, or the chain lock is held while waiting for other rows, which can deadlock.

**Rationale**: Atomicity comes from the database rather than from compensation code. Call sites keep the current `Record` signature. The chain lock is held only for the final writes of a transaction.

**Alternatives considered**:
- *Return an error from `Record` and compensate in each caller*: undoing ~190 different changes is not credible.
- *Write immediately inside the transaction*: holds the chain lock for the rest of long transactions and invites deadlocks.
- *Write through a queue after commit*: the action is already applied when recording fails.

## R2. Actions that cannot be undone

**Decision**: Each catalog entry declares a recording mode.

| Mode | Used for | If recording fails |
|------|----------|--------------------|
| `transactional` | Every privileged change stored in the database | Change is rolled back |
| `before` | Sign-in success, impersonation start, export, token issuance outside a transaction | Action is refused |
| `after` | Denied attempts, sign-out, system startup and shutdown, and non-privileged content events from the notifier | Event is spooled and admins are alerted |

The spool is a directory, `<APP_DATA_PATH>/audit-spool`, with one file per event. Each file is redacted already, written by temp file + fsync + rename, and authenticated with the integrity key so that a planted file is rejected. Web processes replay the spool at startup and every 30 seconds. The directory can be shared by cluster nodes and command-line processes, so a process claims a file by renaming it, and stale claims are released after 10 minutes. A replayed event keeps its original time and identifier and carries `"late": true`. The event's identifier is looked up under the chain lock, which prevents double recording. If the spool also fails, the error is logged and site admins are alerted by mail, because the database may be down.

In tests and development builds, recording a `transactional` action outside a transaction while compliance mode is on panics. This turns a missed call site into a test failure.

**Alternatives considered**: `modules/queue` can be backed by Redis or memory, so its durability depends on configuration.

## R3. Integrity chain

**Decision**: One instance-wide HMAC-SHA-256 chain, extended synchronously in the before-commit hook.

1. `UPDATE audit_chain_state SET last_seq = last_seq + n WHERE id = 1` takes the row lock.
2. Read the previous MAC, compute `mac = HMAC(key, prev_mac || canonical(event))` for each event, insert the events, store the new head.
3. Commit releases the lock.

`canonical(event)` is a versioned, length-prefixed encoding of every stored column except the row id and the MAC itself. It includes the sequence number and identifier. Strings are made valid UTF-8, stripped of NUL and cut to column size *before* the MAC is computed, so all four databases return the same bytes.

The lock makes `seq` gap-free and equal to commit order. That is what lets delivery (R7) use a plain cursor without missing late commits.

**Key**: `[audit] INTEGRITY_KEY` or `INTEGRITY_KEY_URI`, loaded with the existing `loadSecret`, at least 32 bytes. Gitea refuses to start in compliance mode without it. `gitea generate secret AUDIT_INTEGRITY_KEY` creates one. Each event stores a short key identifier. If it does not match the configured key, verification reports the event as *unverifiable*, never as valid.

**Rationale**: No unprotected window exists between recording and sealing. The write cost is one row update and one insert.

**Alternatives considered**:
- *Seal in the background*: scales better, but events can be removed undetected before sealing.
- *One chain per organization*: less contention, but no single proof for the instance, and transfers belong to two.
- *Derive the key from `SECRET_KEY`*: that setting falls back to a publicly known default.
- *Generate and save the key automatically*, as `INTERNAL_TOKEN` does: nodes of a cluster can generate different keys, and `app.ini` may be read-only.
- *Signatures instead of HMAC*: would let auditors verify alone, but a server compromise still exposes the key. Can be added later as a new chain version.

**Risk**: Privileged actions serialize on one row at commit. They are rare compared with reads and pushes. The benchmark in the quickstart checks the 10% limit (SC-011) on all databases.

**Measured**: An event adds about 2 to 4 ms, which is more than 10% of the fastest actions. Under constant load by 20 clients, waiting for the chain dominates on MySQL. The design was kept, because every alternative below gives up a guarantee, and the difference is not noticeable to users at a realistic rate. See the results in [quickstart.md](quickstart.md#results).

### Purges, gaps and unprotected events

`audit_chain_segment` rows explain every authorized discontinuity. Each is authenticated with the key.

- `purged`: a contiguous sequence range with the MAC before it and the MAC of its last event, so the surviving neighbors still verify. Adjacent ranges are merged. Holds can split a purge into several ranges.
- `unprotected`: a range of row ids recorded before compliance mode or while it was off.

Verification fails on a missing sequence number not covered by a segment, a row without a sequence number outside an `unprotected` range, a duplicate sequence number, or a MAC mismatch. When it meets a gap it rereads the segments once, because a purge may be running in another process.

### Checkpoints

A checkpoint holds the chain id, sequence number, MAC, key id, time and an HMAC. It is available in the admin area, the API, the command line and the site stream. Every streamed site event also carries its own sequence number and MAC, so any delivered event works as evidence. If a checkpoint points into the middle of a purged range, verification says it can no longer be compared.

An attacker who can write to the database can roll back both events and head to an earlier genuine state. Only an external checkpoint reveals that. The documentation must say so.

## R4. Owning organization and target

**Decision**: Add `org_id`/`org_name` and `prev_org_id`/`prev_org_name` to the event. The second pair is set only by a completed transfer. Resolved at recording time from the repository or package owner.

Queries for an organization run two indexed range scans, one per column, and merge them. An `OR` over two columns prevents ordered index use on large tables.

The migration sets `org_id` for legacy events whose scope is an organization, because that ownership is certain. Legacy repository events stay without one, as the spec requires.

Also add an explicit target (`target_type`, `target_id`, `target_name`), defaulting to the scope. Without it, "added user X as collaborator" cannot be found or held by user X, whose id is not recorded today.

`audit.Record` keeps its signature. Two typed values can be mixed into its variadic arguments: `audit.Target(...)` and `audit.Change(field, old, new)`. When compliance mode is off they are ignored, so stored records do not change.

**Alternatives considered**: a join table between events and organizations adds a second table to protect with the chain, for one rare case.

## R5. Confidentiality

**Decision**: Four layers, applied in this order before queuing, logging or spooling.

1. **Declared fields**: each catalog entry lists its fields and their kind (`text`, `name`, `bool`, `enum`, `id`, `url`, `commit`). Undeclared fields are dropped. Their name, not value, is logged, and tests panic.
2. **Field names**: compared after lowercasing and removing `_`, `-`, `.` and spaces, against the fixed list plus site additions. A match becomes `***`. Matching is by containment, so `webhook_secret` matches `secret`. The fixed list applies to fields of kind `text` and to every key under `changes`. Existing fields such as `secret`, `token` (item names) and `token_scope` (an enumeration) have other kinds and stay readable. Site additions apply to every kind.
3. **Kinds**: `url` keeps only scheme, host and port, followed by `/***` if anything was removed. There is no reliable way to tell a harmless path from a credential. Webhooks, mirrors and streams are identified by their id as well.
4. **Value patterns**: URL user information, `Bearer`/`Basic`/`token` authorization values, PEM private keys, `gta_`, `gto_` and `gdt_` tokens, JWTs, and 40-character hexadecimal access tokens. The last also matches SHA-1 commits, so fields of kind `commit` are exempt from that one pattern.

The message is rendered from the redacted values. Then values over 4 KiB and metadata over 64 KiB are shortened with `…[truncated]`. A panic or error in redaction replaces the field with `***`.

**Legacy events** are redacted on read by the same function, and their message is rendered again from the template. The stored message is never shown in compliance mode.

Only declared values are passed to `Record`, so scenario 5 of story 1 (a secret in an unknown field) is met by layer 1, not by guessing.

**Limitation**: a user who names a repository after their password defeats any filter. Documentation says so.

## R6. Query, paging and export

**Decision**: Keyset paging on `(timestamp_unix, id)`. The first page fixes the highest visible id; later pages stay below it. Row ids are assigned under the chain lock, so they follow commit order.

The cursor is an encrypted value (`modules/secret`) holding position, upper bound and a hash of scope and filters. A cursor from a different query is refused. Authorization conditions are always added from the caller, so a manipulated cursor cannot widen a result. Encryption keeps the instance-wide position from organization owners (FR-028).

The API follows GitHub: `after`, `before`, `limit`, `order` and a `Link` header. The web pages show *Newer* and *Older* links.

**Departure from the backend guidelines**: no `page` parameter and no `X-Total-Count`. Offsets break FR-025, and counting a filtered set of 10 million rows breaks SC-009.

Exports write NDJSON in batches with the same keyset reader. The last line is `{"type":"export_end","complete":true,"count":N}`. A file without it is incomplete. The existing count header would need a full count and a client that keeps headers.

Organization, repository and user views hide events older than the retention age. Otherwise a surviving old event would reveal a legal hold (FR-028, story 5 scenario 6).

**Prior art**: [GitHub audit log API](https://docs.github.com/en/enterprise-cloud@latest/rest/enterprise-admin/audit-log) uses `after`/`before` cursors from the `Link` header.

## R7. Streaming

**Decision**: One worker goroutine per destination, reading events by `seq` from a stored cursor. No copies of events and no use of `modules/queue`.

- **Wake-up**: an after-commit signal in the same process, plus a poll every 5 seconds for events written by other processes.
- **Single sender**: `globallock.TryLock` per destination. Clusters need the Redis lock, as cron already does. Without it the result is duplicates, which at-least-once delivery permits.
- **Batches**: up to 500 events or 1 MiB. The cursor moves only after a 2xx response, or after the TLS write is flushed for syslog.
- **Retry**: 5 seconds, doubling to 5 minutes, with jitter, without limit.
- **Rejected events**: on 400, 413 or 422 the batch is halved to isolate the event. After 10 attempts it is recorded as undeliverable and skipped. Other statuses, such as 401 or 404, indicate a configuration problem and block the stream instead of discarding events.

Syslog over TCP has no acknowledgment. A connection lost after a flush can lose the last batch. To reduce this, the worker keeps the cursor of the previous batch and resends that batch after any reconnect. The documentation recommends HTTPS where loss is unacceptable.

**HTTPS**: `egress.NewSecurityPolicy("audit stream").NewHTTPTransport()`, TLS 1.2 or later, system roots, never `InsecureSkipVerify`. Redirects are not followed; a 3xx is a failure. This removes redirect-based SSRF and credential forwarding. Addresses containing user information or a query are refused.

**Syslog**: RFC 5424 with octet-counted framing ([RFC 6587](https://www.rfc-editor.org/rfc/rfc6587)) over TLS ([RFC 5425](https://www.rfc-editor.org/rfc/rfc5425)), dialed with the same policy's `NewDialContext`. It does not use an HTTP proxy. The body is the event's JSON, whose encoding escapes control characters.

**Credentials**: for HTTPS, the full `Authorization` header value, as webhooks do. For syslog, a PEM client certificate and key. Encrypted with `secret.EncryptSecret`.

**Errors**: only a category is stored and shown. Site admins see `denied_by_policy`, `dns`, `connect`, `tls`, `timeout`, `http_<status>`. For organization owners the first five collapse into `unreachable`, because telling a denied address from a closed one maps the internal network.

**Private certificate authorities**: added to the operating system's trust store. No application setting.

**Alternatives considered**: reusing webhooks fails on ordering, on `SKIP_TLS_VERIFY`, and on storing response bodies. One queue item per event and destination multiplies writes and loses order.

**Prior art**: GitLab also states that events can repeat and offers an `id` for removing duplicates ([documentation](https://docs.gitlab.com/administration/compliance/audit_event_streaming/)).

### Changing a destination

Each configuration is its own row. Saving a new address, disabling or removing sets the old row to `draining` with `end_seq` equal to the event that describes the change. It stops at that event or after 24 hours. The new row starts at the same event. Changing only the credential keeps the row. A deleted organization's stream drains the same way.

### Health

Each destination is probed every 5 minutes when idle. For the site stream the probe is a checkpoint, which also satisfies FR-054. Three consecutive failures make it unhealthy and one success makes it healthy. Only the change is recorded and mailed.

## R8. Retention and holds

**Decision**: A single `audit_policy` row, a table of holds and a table of pending changes. The existing `delete_old_audit_events` task keeps its name and calls the new purge.

- **Default**: stored on first enablement as the larger of 365 and `RETENTION_DAYS`, or forever if that is 0.
- **Minimum**: `[audit] MIN_RETENTION_DAYS = 90`. The effective age is never below it.
- **Once a policy row exists**, it governs whether or not compliance mode is on. `OLDER_THAN` and `RETENTION_DAYS` are then ignored. Without a row, the task behaves as today.
- **Holds cannot be edited**. Changing one means placing a new hold and lifting the old one. Narrowing thus gets the waiting period automatically.
- **Pending changes** become effective by time comparison, not by a job, so a stopped scheduler cannot delay or repeat them. The next purge records that they were applied.

**Races**: placing a hold and each purge batch both first update the policy row, which serializes them. The purge reads holds after taking that lock. Batches delete 1,000 events with their segments in one transaction. Locks are always taken in the order policy, then chain.

**Interrupted purge**: `audit_purge` holds the run's state. The next run finishes the record before starting, so exactly one event is recorded per run.

**Undelivered events** that a purge removes are counted per destination and recorded as a delivery gap.

## R9. Notifications

**Decision**: Mail to every active site admin, or to organization owners for their stream, plus an admin system notice. Pages show a banner while the condition lasts, because mail may be disabled. The mailer already imports `services/audit`, so notifying code lives in new subpackages.

## R10. Coverage of the event catalog

Missing today, to be added as compliance-only actions so that behavior with the mode off is unchanged:

| Area | New actions | Where |
|------|-------------|-------|
| Authentication | `user:authentication:success`, `user:authentication:fail`, `user:authentication:signout` | Success: `handleSignInFull`, `handleSignInNonInteractive`, remember-me, account activation. Failure: `auth.UserSignIn`, the common password check |
| Organizations | `organization:member:add`, `organization:settings:update` | `services/org` |
| Repositories | `repository:settings:update`, `repository:mirror:push:update` | `routers/*/repo`, `services/mirror` |
| Packages | `{organization,user}:package:{add,link,unlink}` | `services/packages` |
| Actions | `*:runner:add` | `routers/api/actions/runner` `Register` |
| Accounts | `user:serviceaccount:update`, `user:key:chef:regenerate` | `services/user`, `routers/web/user/setting` |
| Audit system | See the [event catalog](contracts/event-catalog.md) | `services/audit/*` |

**Sign-in** means creating a session. A request authenticated by token or basic authentication is not a sign-in, but a rejected password for an existing account is recorded on every route.

Privileged events now recorded by the notifier (repository creation, forking, renaming, transfer, default branch, tag removal, package deletion) move into their services, because notifiers run after commit. With compliance mode off the hooks preserve the result.

Repository creation is recorded in the transaction that marks the repository ready. If recording fails, the existing cleanup removes the repository.

**Left out on purpose**, found by comparing all routes, services and background jobs with FR-003:

| State change | Reason |
|--------------|--------|
| A single-use (ephemeral) runner disappears after its only job | It is part of the runner's definition, recorded with `*:runner:add`. The deletion happens in the model layer while a job ends, where no service can be called |
| Packages lose their repository link when the repository is deleted | Follows from `repository:delete` |
| A single file of a package version is removed | The version stays published. Removing its last file removes the version, which is recorded |
| A user changes the Actions defaults of their personal account | Not an organization or instance setting. The same setting on a repository or organization is recorded |
| `login_name` of an account changes without anything else | Only used to find the account at its authentication source. Changing the source itself is recorded |
| An SSH or GPG key is verified, a stale external link is removed during sign-in | Neither grants access |
| Badges, profile fields, avatars of users, stars, watches, blocked users, notification and display settings | Not privileged. Collaborations that end because of a block are recorded |
| Replacing a repository avatar with another one | The setting only records whether there is one |
| Package cleanup rules, LFS locks, LFS garbage collection | Not in FR-003. The package versions a rule removes are recorded |
| Pushed commits, branch creation and deletion | Repository content, which Git records itself. Settings changed by push options are recorded |

## R11. Enabling and disabling compliance mode

**Decision**: `[audit] COMPLIANCE_MODE = false`. The web process compares it with `audit_chain_state.enabled` at startup and records a difference in the chain. Turning the mode off writes a final chained event. Turning it on creates an `unprotected` segment for everything recorded without a sequence number. If the last state was never closed, for example because recording was disabled as well, the interval is marked at the next startup.

Command-line processes only read the state. Two web nodes with different settings are an operator error: each would record a change at startup, which makes the problem visible.

## R12. Page locations

**Decision**: In compliance mode, `/-/admin/audit` with tabs for log, streaming, retention and holds, integrity and settings, and `/org/{org}/settings/audit` reached from an **Audit** tab in the organization menu. The current addresses redirect there. With the mode off, current pages and navigation are unchanged.

Server-rendered templates with `fetch-action` forms are enough. No Vue component is needed.
