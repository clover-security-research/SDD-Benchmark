# Research: Audit Log & Compliance Streaming

Each item records what the repository already does (verified by reading the files named), the decision, and the alternatives rejected. No open `NEEDS CLARIFICATION` items remain; decisions taken without a stakeholder answer are marked **(assumed)** so the security team can revisit them.

## 1. Where the audit store lives

**Finding**: `models/audit/audit_event.go` defines the `audit_event` table (ID, action, actor and credential, impersonator, scope, origin, message, metadata JSON, IP, timestamp). `services/audit/event.go` writes it through `writeEvent`, which logs and drops errors. `modelmigration/v28/v353.go` created the table. `models/audit/action.go` defines about 172 actions with message templates (a count of `define(` calls, which includes the function declaration itself).

**Decision**: Extend this table and catalog. No second store.

**Rationale**: Spec Assumptions already state this. A second store would duplicate scope, origin and actor logic and the existing UI and export.

**Alternatives considered**: A separate `compliance_event` table. Rejected: two stores would need to be kept consistent for holds, purge and export.

## 2. Fail-closed recording (FR-005, FR-006)

**Finding**: `writeEvent` returns nothing and logs on insert failure. Many call sites are notifier callbacks (`services/audit/notifier.go`) that run after the change is committed (for example `RenameRepository`, `TransferRepository`). Direct call sites exist in routers (`routers/web/repo/setting/deploy_key.go`) and services (`services/repository/delete.go`). `models/db/context.go` provides `WithTx` and `InTransaction`.

**Decision**: When `[audit] COMPLIANCE` is on, the write happens inside the same `db.WithTx` as the change for catalog actions. Failure to insert returns an error that aborts the transaction. Notifier-only actions that cannot be moved into the transaction are listed in the tasks as a known gap to close one by one; the spec's FR-005 is met for every action whose call site is converted. When COMPLIANCE is off, behavior is unchanged (FR-044).
**(assumed)**: The completeness review in the tasks phase decides for each catalog action whether it is converted or documented as non-transactional. A small number of notifier events may be post-commit; this is a risk the security team must accept or ask to be converted.

**Rationale**: A post-commit write cannot make the action fail. A transactional write is the only way to satisfy "the action MUST fail" (FR-005).

**Alternatives considered**: (a) Keep best-effort writes and retry in the background. Rejected: a successful action with no record violates FR-005. (b) Write to a durable outbox in the same transaction and deliver later. Rejected for 1.29: it adds a second store and does not give the failure behavior required. Revisit if the transactional conversion is too large.

### Completeness review results

**Definition used** (the spec defines the catalog only as "the security-relevant actions already defined by the audit system", spec Assumptions): an action is security-relevant if it changes access (membership, teams, collaborators, visibility, account status, branch and tag protection, auth sources), credentials or keys (passwords, emails, 2FA, WebAuthn, tokens, OAuth2 apps and grants, SSH, GPG and principal keys, impersonation), secrets, webhooks or mirror destinations, ownership (transfers, user, org and repository deletion), runner registration tokens, system configuration, or deletes content (repositories, releases, tags, wiki pages, issues, pull requests, comments, reviews, packages). 130 of the 172 catalog actions match. The other 42 are excluded: startup and shutdown, variables (not secrets), Actions workflow enable, disable and dispatch, projects, creates, renames, archive, convert, default branch, PR merge and wiki page update.

**Status**: `transactional` means the call is inside the same `db.WithTx`/`TxContext` closure on its call path. `post-commit` means it runs after the service returns or from a router. `mixed` means one call path is transactional and another is post-commit; the note names the transactional path. `+N more` counts other direct call sites. Scoped and dynamic actions (`audit.RecordScoped`, `recordAudit`, `recordTeamAudit`, notifiers) are attributed to the line that passes the action.

| Action | Call site | Status | Note |
|---|---|---|---|
| user:impersonation:start | routers/api/v1/api.go:131 (+1 more) | post-commit (session switch, not rollbackable) | |
| user:impersonation:exit | routers/web/auth/auth.go:480 | post-commit (session switch, not rollbackable) | |
| user:create | cmd/admin_user_create.go:229 (+10 more) | transactional | |
| user:delete | services/user/user.go:292 | transactional | in the `WithTx` at :229 |
| user:authentication:fail:twofactor | routers/web/auth/2fa.go:90 (+8 more) | post-commit | |
| user:authentication:source:update | services/user/update.go:303 | transactional | in `UpdateAuth`'s `WithTx` |
| user:status:active | services/user/update.go:211 (+1 more) | transactional | |
| user:status:restricted | services/user/update.go:217 | transactional | |
| user:status:admin | services/user/update.go:214 | transactional | |
| user:status:prohibitlogin | services/user/update.go:306 | transactional | |
| user:type:update | services/user/update.go:223 | transactional | |
| user:password | services/user/update.go:300 | transactional | |
| user:password:resetrequest | routers/web/auth/password.go:98 | post-commit (the reset email is sent first and cannot be rolled back) | |
| user:visibility:update | services/user/update.go:220 | transactional | |
| user:email:primary | services/user/email.go:76 (+2 more) | transactional | |
| user:email:add | services/user/email.go:121 | transactional | |
| user:email:activate | routers/web/admin/emails.go:138 (+1 more) | transactional | |
| user:email:remove | services/user/email.go:156 | transactional | |
| user:twofactor:enable | routers/web/user/setting/security/2fa.go:282 | transactional | |
| user:twofactor:regenerate | routers/web/user/setting/security/2fa.go:62 | transactional | |
| user:twofactor:disable | cmd/admin_user_disable_2fa.go:72 (+2 more) | transactional | |
| user:webauth:add | routers/web/user/setting/security/webauthn.go:137 | transactional | |
| user:webauth:remove | routers/web/user/setting/security/webauthn.go:188 | transactional | |
| user:externallogin:add | services/externalaccount/user.go:51 (+1 more) | transactional | |
| user:externallogin:remove | routers/web/user/setting/security/security.go:58 | transactional | |
| user:accesstoken:add | routers/api/v1/user/app.go:154 (+3 more) | transactional | |
| user:accesstoken:regenerate | routers/web/user/setting/applications.go:182 | transactional | |
| user:accesstoken:remove | routers/api/v1/user/app.go:225 (+2 more) | transactional | |
| user:oauth2application:add | routers/api/v1/user/app.go:272 (+1 more) | transactional | web via `oauth2_common.go:77` |
| user:oauth2application:update | routers/api/v1/user/app.go:452 (+1 more) | transactional | web via `oauth2_common.go:135` |
| user:oauth2application:secret | routers/api/v1/user/app.go:453 (+1 more) | transactional | web via `oauth2_common.go:158` |
| user:oauth2application:grant | routers/web/auth/oauth2_provider.go:449 (+1 more) | transactional | |
| user:oauth2application:revoke | routers/web/user/setting/oauth2_common.go:208 | transactional | |
| user:oauth2application:remove | routers/api/v1/user/app.go:354 (+1 more) | transactional | web via `oauth2_common.go:177` |
| user:key:ssh:add | routers/api/v1/user/key.go:222 (+2 more) | transactional | sync path `ssh_key_sync.go:74` is in its own `WithTx` |
| user:key:ssh:remove | services/asymkey/ssh_key.go:44 (+1 more) | transactional | `ssh_key_sync.go:38` is inside `db.WithTx2` at :25 |
| user:key:principal:add | routers/web/user/setting/keys.go:88 | transactional | in `services/asymkey/ssh_key_principals.go` |
| user:key:principal:remove | services/asymkey/ssh_key.go:39 | transactional | |
| user:key:gpg:add | routers/api/v1/user/gpg_key.go:158 (+1 more) | transactional | |
| user:key:gpg:remove | routers/api/v1/user/gpg_key.go:294 (+1 more) | transactional | |
| user:secret:add | routers/api/v1/user/action.go:62 | transactional | dynamic action; web via `routers/web/shared/secrets/secrets.go:46` |
| user:secret:update | routers/api/v1/user/action.go:62 | transactional | same call as add |
| user:secret:remove | routers/api/v1/user/action.go:98 | transactional | web via `secrets.go:62` |
| user:webhook:add | routers/api/v1/utils/hook.go:272 | transactional | shared helper `addHook` records in its `WithTx` at :268 |
| user:webhook:update | routers/api/v1/utils/hook.go:416 | transactional | shared helper `editHook` records in its `WithTx` at :412 |
| user:webhook:remove | routers/web/user/setting/webhooks.go:47 | transactional | |
| user:runner:token | routers/web/shared/actions/runners.go:278 | transactional | in the `WithTx` at :274; API `routers/api/v1/shared/runners.go:33` too |
| user:runner:update | routers/web/shared/actions/runners.go:362 | transactional | single path in the `WithTx` at :358; bulk path `runners.go:431` is in the `WithTx` at :416 |
| user:runner:remove | routers/web/shared/actions/runners.go:312 | transactional | in the `WithTx` at :308; bulk path `runners.go:423` is in the `WithTx` at :416 |
| user:package:remove | services/audit/notifier.go:193 | transactional | `audit.RecordPackageRemoveTx` in each deletion's `WithTx` (packages service and package routers); notifier skips it |
| organization:delete | services/org/org.go:90 | transactional | in the `WithTx` at :66 |
| organization:visibility | services/org/org.go:189 | transactional | in the `WithTx` at :168 |
| organization:member:remove | services/org/user.go:103 | transactional | `RemoveOrgUser` records in its `WithTx`; `RemoveTeamMember` path is transactional (`team.go:362`, inside `WithTx` at :369) |
| organization:team:add | services/org/team.go:98 | transactional | in the `WithTx` at :68 |
| organization:team:update | services/org/team.go:164 | transactional | in the `WithTx` at :111 |
| organization:team:permission | services/org/team.go:166 | transactional | in the `WithTx` at :111 |
| organization:team:remove | services/org/team.go:223 | transactional | in the `WithTx` at :175 |
| organization:team:member:add | services/org/team.go:270 | transactional | in the `WithTx` at :244 |
| organization:team:member:remove | services/org/team.go:375 | transactional | in `RemoveTeamMember`'s `WithTx` at :363 |
| organization:teamaccess:update | services/user/update.go:226 | transactional | |
| organization:oauth2application:add | routers/web/user/setting/oauth2_common.go:77 | transactional | shared handler for user, org and system apps |
| organization:oauth2application:update | routers/web/user/setting/oauth2_common.go:135 | transactional | shared handler |
| organization:oauth2application:secret | routers/web/user/setting/oauth2_common.go:158 | transactional | shared handler |
| organization:oauth2application:remove | routers/web/user/setting/oauth2_common.go:177 | transactional | shared handler |
| organization:secret:add | routers/api/v1/org/action.go:120 | transactional | web via `routers/web/shared/secrets/secrets.go:46` |
| organization:secret:update | routers/api/v1/org/action.go:120 | transactional | same call as add |
| organization:secret:remove | routers/api/v1/org/action.go:161 | transactional | web via `secrets.go:62` |
| organization:webhook:add | routers/api/v1/utils/hook.go:272 | transactional | shared helper `addHook` records in its `WithTx` at :268 |
| organization:webhook:update | routers/api/v1/utils/hook.go:416 | transactional | shared helper `editHook` records in its `WithTx` at :412 |
| organization:webhook:remove | routers/web/org/setting.go:182 | transactional | |
| organization:runner:token | routers/web/shared/actions/runners.go:278 | transactional | in the `WithTx` at :274 |
| organization:runner:update | routers/web/shared/actions/runners.go:362 | transactional | single path in the `WithTx` at :358; bulk path `runners.go:431` |
| organization:runner:remove | routers/web/shared/actions/runners.go:312 | transactional | in the `WithTx` at :308; bulk path `runners.go:423` |
| organization:package:remove | services/audit/notifier.go:193 | transactional | same as user:package:remove |
| repository:delete | services/repository/repository.go:83 (+2 more) | post-commit | `delete.go:419` runs outside the org transaction by design (`services/org/org.go:58`); removes repository files on disk, which cannot roll back |
| repository:visibility:update | services/repository/repository.go:148 (+2 more) | transactional | `UpdateRepository` and `MakeRepoPrivate` record inside their `WithTx`; push-to-create in `routers/private/hook_post_receive.go` too |
| repository:mirror:push:add | routers/api/v1/repo/mirror.go:374 (+1 more) | post-commit | registers a git remote after the insert, which cannot roll back |
| repository:mirror:push:remove | services/mirror/mirror_push.go:103 | transactional | DB delete and record in one `WithTx`; git remote is removed first |
| repository:mirror:pull:update | services/mirror/mirror_pull.go:74 | transactional | update and record in one `WithTx` |
| repository:signingverification | routers/web/repo/setting/setting.go:709 | transactional | update and record in one `WithTx` |
| repository:transfer:start | services/audit/notifier.go:50 | post-commit | notifier; triggered from `services/repository/transfer.go:510` |
| repository:transfer:finish | services/audit/notifier.go:46 | post-commit | notifier; triggered from `transfer.go:89` and `:507` |
| repository:transfer:cancel | services/repository/transfer.go:547 (+1 more) | transactional | record inside the cancel closures at :520 and :589 |
| repository:wiki:delete | services/wiki/wiki.go:378 | post-commit | `WithTx` at :387 follows the call |
| repository:collaborator:add | services/repository/collaboration.go:79 (+2 more) | transactional | `AddOrUpdateCollaborator` records inside its `WithTx`; `create.go:406` does not record |
| repository:collaborator:access | services/repository/collaboration.go:81 (+1 more) | transactional | same as add |
| repository:collaborator:remove | services/repository/collaboration.go:126 | transactional | record inside `deleteCollaboration`'s `WithTx` |
| repository:collaborator:team:add | services/repository/repo_team.go:35 (+2 more) | transactional | `repo_team.go` records inside its `WithTx`; `transfer.go:366` records inside the transfer's transaction |
| repository:collaborator:team:remove | services/repository/repo_team.go:120 (+1 more) | transactional | record inside the `WithTx` of each removal |
| repository:branch:protection:add | routers/api/v1/repo/branch.go:810 (+1 more) | transactional | change and record in one `WithTx` |
| repository:branch:protection:update | routers/api/v1/repo/branch.go:1101 (+1 more) | transactional | change and record in one `WithTx` |
| repository:branch:protection:remove | routers/api/v1/repo/branch.go:1202 (+1 more) | transactional | change and record in one `WithTx` |
| repository:tag:protection:add | routers/api/v1/repo/tag.go:449 (+1 more) | transactional | change and record in one `WithTx` |
| repository:tag:protection:update | routers/api/v1/repo/tag.go:553 (+1 more) | transactional | change and record in one `WithTx` |
| repository:tag:protection:remove | routers/api/v1/repo/tag.go:616 (+1 more) | transactional | change and record in one `WithTx` |
| repository:webhook:add | routers/api/v1/utils/hook.go:140 | transactional | shared helper `addHook` records in its `WithTx` |
| repository:webhook:update | routers/api/v1/utils/hook.go:332 | transactional | shared helper `editHook` records in its `WithTx` |
| repository:webhook:remove | routers/web/repo/setting/webhook.go:756 | transactional | change and record in one `WithTx`; API `routers/api/v1/repo/hook.go:430` too |
| repository:deploykey:add | routers/web/repo/setting/deploy_key.go:73 (+3 more) | transactional | every add site records inside `WithTx2` |
| repository:deploykey:regenerate | routers/web/repo/setting/deploy_key.go:122 | transactional | change and record in one `WithTx2` |
| repository:deploykey:remove | services/asymkey/deploy_key.go:70 | transactional | record inside the `WithTx2` at :59; authorized_keys rewrite stays after commit |
| repository:secret:add | routers/api/v1/repo/action.go:149 | transactional | web via `secrets.go:46` is transactional too |
| repository:secret:update | routers/api/v1/repo/action.go:149 | transactional | same call as add |
| repository:secret:remove | routers/api/v1/repo/action.go:197 | transactional | web via `secrets.go:62` is transactional too |
| repository:runner:token | routers/web/shared/actions/runners.go:278 | transactional | API `routers/api/v1/shared/runners.go:32` and `routers/private/actions.go:41` are transactional too |
| repository:runner:update | routers/web/shared/actions/runners.go:356 | transactional | bulk path `runners.go:417` and API `routers/api/v1/shared/runners.go` too |
| repository:runner:remove | routers/web/shared/actions/runners.go:312 | transactional | bulk path `runners.go:411` and API `routers/api/v1/shared/runners.go` too |
| repository:release:remove | services/release/release.go:466 | post-commit | after `WithTx` at :317 closes |
| repository:tag:remove | services/audit/notifier.go:187 | post-commit | notifier; triggered from `services/repository/push.go:115`, `:299` and `release.go:428` |
| wiki:page:delete | services/audit/notifier.go:176 | post-commit | notifier; triggered from `routers/web/repo/wiki.go:717` |
| issue:delete | services/audit/notifier.go:101 | post-commit | notifier; triggered from `services/issue/issue.go:196` |
| pr:delete | services/audit/notifier.go:101 | post-commit | same notifier as issue:delete |
| issue:comment:delete | services/audit/notifier.go:153 | post-commit | notifier; triggered from `services/issue/comments.go:155` |
| pr:comment:delete | services/audit/notifier.go:153 | post-commit | same notifier as issue:comment:delete |
| pr:review:delete | routers/api/v1/repo/pull_review.go:452 | post-commit | |
| pr:review:dismiss | services/audit/notifier.go:180 | transactional | both paths record inside `WithTx`: `DismissApprovalReviews` (`review.go:405`) and `DismissReview` (now wrapped) |
| system:config:update | routers/web/admin/config.go:170 | transactional | |
| system:authenticationsource:add | services/auth/source.go:22 | post-commit (the provider is registered after the insert and cannot be rolled back) | |
| system:authenticationsource:update | services/auth/source.go:34 | post-commit (the provider is registered after the update and cannot be rolled back) | |
| system:authenticationsource:remove | services/auth/source.go:70 | post-commit (the provider is unregistered before the delete and cannot be rolled back) | |
| system:webhook:add | routers/api/v1/utils/hook.go:272 | transactional | `AddSystemHook` goes through `addHook`'s `WithTx` at :268 |
| system:webhook:update | routers/api/v1/utils/hook.go:416 | transactional | `EditSystemHook` goes through `editHook`'s `WithTx` at :412 |
| system:webhook:remove | routers/api/v1/admin/hooks.go:208 | transactional | |
| system:oauth2application:add | routers/web/user/setting/oauth2_common.go:77 | transactional | admin UI via `routers/web/admin/applications.go` |
| system:oauth2application:update | routers/web/user/setting/oauth2_common.go:135 | transactional | admin UI |
| system:oauth2application:secret | routers/web/user/setting/oauth2_common.go:158 | transactional | admin UI |
| system:oauth2application:remove | routers/web/user/setting/oauth2_common.go:177 | transactional | admin UI |
| system:runner:token | routers/web/shared/actions/runners.go:278 | transactional | in the `WithTx` at :274 |
| system:runner:update | routers/web/shared/actions/runners.go:362 | transactional | single path in the `WithTx` at :358; bulk path `runners.go:431` |
| system:runner:remove | routers/web/shared/actions/runners.go:312 | transactional | in the `WithTx` at :308; bulk path `runners.go:423` |

**Counts** (130 actions): 110 transactional, 20 post-commit, 0 mixed. The former mixed rows (the runner update and remove variants, `user:key:ssh:remove`, `organization:member:remove`, `repository:collaborator:add`, `repository:collaborator:access`, `repository:collaborator:team:add` and `pr:review:dismiss`) now record on every path, and the runner token and webhook add and update rows were converted as well. Of the two files T022 names as transactional, `routers/web/repo/setting/deploy_key.go` now records inside `WithTx2` through `audit.RecordTx`, while `services/repository/delete.go` is still post-commit on every path (`audit.Record` at :419).

**Gap actions**: security-relevant events with no audit call, or no catalog entry.

- `user:authentication:fail:password` (no catalog entry, no call). Add to T017. Place the call in `routers/web/auth/auth.go` `SignInPost` after `auth_service.UserSignIn` (:308) fails, and in `services/auth/basic.go` for failed API basic auth.
- `user:block` and `user:unblock` (no catalog entry, no call). Blocking changes access between two users. Add to T017 only if the security team agrees. Place: `services/user/block.go` `BlockUser` (:69) and `UnblockUser` (:282). Collaborator removal during a block is already recorded through `deleteCollaboration`.
- `repository:delete` is missing from the instance-maintenance path `services/doctor/repository.go:61` (`DeleteRepositoryDirectly`). No catalog entry is needed; a call is needed.
- Package version deletion without `PackageDelete` (no catalog entry needed; a call is needed). The retention cron `services/packages/cleanup/cleanup.go:78` and the API paths in `routers/api/packages/cargo/cargo.go:248`, `terraform/terraform.go:231` and `container/manifest.go:282` call `DeletePackageVersionAndReferences` without notifying. Decide whether a system actor is recorded for retention cleanup.

**Excluded from review by definition**: 42 catalog actions (startup and shutdown, variables, Actions workflow enable, disable and dispatch, projects, creates, renames, archive, convert, default branch, PR merge, wiki page update) are not security-relevant under the definition above.

## 3. Hash chain (FR-035, FR-036, edge case "validation during writes")

**Finding**: No hash exists on `audit_event`. XORM Gotchas in `docs/guidelines-backend.md`: `ForUpdate` only works on MySQL and PostgreSQL and rejects TEXT in MSSQL; `READ_COMMITTED_SNAPSHOT` is used on MSSQL.

**Decision**: Keep a single chain-head row (last event ID and hash). Each insert, in the same transaction, locks that row (`ForUpdate` where supported; a conditional `UPDATE ... WHERE last_id = ?` retry otherwise), computes `hash = SHA-256(prev_hash || canonical_event_bytes)` and stores it on the event. Validation reads the chain in ID order up to the last committed head and reports the first mismatch or missing ID.

**Rationale**: Linear chain, no forks, computed on every write (FR-035). Validation stops at the committed head, which meets the in-flight edge case.

**Alternatives considered**: Per-row previous-hash lookup without a lock. Rejected: concurrent writers fork the chain. A Merkle tree or external anchor. Rejected: out of scope for detection-only tamper evidence (spec Assumptions).

## 4. Purge keeps the chain valid (US6 scenario 4)

**Decision**: The purge records a summary event that is appended to the chain. The first retained event's `prev_hash` is kept as the chain anchor (stored in the chain-head row as `anchor_hash`), so validation starts from the anchor instead of treating the purged prefix as a gap.

**Rationale**: Without an anchor, validation would report a break at the first retained event after any purge.

## 5. Stream delivery and the 7-day outage (FR-023..FR-025, SC-005)

**Finding**: `modules/queue` provides in-memory and persistent queues (`base_levelqueue.go`, `base_redis.go`). `services/webhook/deliver.go` delivers via the queue with the webhook egress policy. The cron scheduler is `services/cron` with `RegisterTask`. Neither a queue nor the cron task state survives a 7-day outage well: queues are not designed to hold a 7-day backlog of up to 1M events with an ordering guarantee.

**Decision**: A table `audit_stream_delivery` holds one row per destination with `last_event_id` (cursor) and `failing_since`. A cron task (every 30 s, plus a flush when a batch is full) reads events with `id > last_event_id` in ID order, posts a batch, and advances the cursor only on acknowledgement. Backoff is exponential with a cap; the cursor is the only state, so a restart resumes.

**Rationale**: Gives at-least-once delivery with stable ordering (FR-023, FR-024) and an exact 7-day window (`failing_since`, FR-025). Cursor position is queryable for the health view.

**Alternatives considered**: Webhook-style queue of `HookTask` rows. Rejected: per-event rows for 1M events and a duplicated delivery state machine. In-memory batching. Rejected: loses events on restart.

## 6. Syslog transport (FR-020, FR-021)

**Finding**: `modules/log` uses a local syslog writer for log output (`modules/log/color_console_other.go`). No code sends RFC 5424 messages to a remote TLS receiver.

**Decision**: New `modules/syslog` package: builds RFC 5424 messages (PRI, VERSION 1, timestamp, hostname, app name `gitea`, PROCID, MSGID = action, structured data with the event ID, message body as the NDJSON event), and sends them over TLS with framing per RFC 6587 octet counting. Plain TCP and UDP are not implemented.

**Rationale**: FR-020 requires TLS; the existing logger path does not cover remote delivery.

**Alternatives considered**: Pull in a third-party syslog client library. Not chosen by default: it adds a dependency that `docs/guidelines-backend.md` asks to justify and the message format is small. Revisit if the library is already vendored.

## 7. Egress policy for destinations (FR-027)

**Finding**: `modules/egress/policies.go` has `NewWebhookPolicy` and `NewSecurityPolicy`, both driven by `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`. The `BLOCKED_HOST_LIST` and `policy.Strict`/`Lax` modes exist in `modules/egress/policy`.

**Decision**: Add `NewAuditStreamPolicy` following `NewSecurityPolicy`'s usage. Checked on save (rejecting addresses that fail `CheckHost`) and before every delivery, as FR-027 requires.

**Rationale**: Spec Assumptions say destinations follow the existing egress policy, the same as webhooks.

## 8. Sensitive-field redaction (FR-008..FR-011)

**Finding**: No redaction exists. `models/audit/audit_event.go` stores `Metadata` as JSON (`EncodeMetadata`); `services/audit/event.go` `metaPairs` builds it from caller-supplied pairs, so the caller already chooses fields. Spec Assumptions: context is declared per action, which is the main mitigation.

**Decision**: Redact by key, case-insensitively, at any depth, in the write path before insert and again before stream send (defence in depth, because the list can change). Default list: `password`, `token`, `secret`, `private_key`, `access_key`, `authorization`. Site admins add entries in `models/system` settings. Removing a default entry emits a change-control event. Only events written after a change use the new list (FR-011).

**Rationale**: Matches FR-008..FR-011 and the spec's "no raw request bodies" rule.

**Alternatives considered**: Redact stored rows retroactively. Rejected: a rewrite would break the chain (spec edge case).

## 9. Scope enforcement (FR-013..FR-015)

**Finding**: `routers/web/shared/audit/audit.go` already takes a `ScopeType`/`ScopeID` from the route, and `routers/web/org/setting/audit.go` serves the org view. `models/audit/scopes.go` defines the scope types. `models/audit/audit_event.go` `ToConds` applies scope independently (a missing ID narrows rather than widens).

**Decision**: The service layer checks the caller's role on every query, export and stream request (`organization.IsOrganizationOwner`, `models/organization/org_user.go`, and site admin status). Requests for another org or instance scope from a non-site-admin return 403 with no rows. No caching of rights (spec Assumptions).

**Rationale**: Refusal instead of silent filtering (FR-014); matches SC-003.

## 10. Query pagination and export (FR-016..FR-018, SC-010, SC-011)

**Finding**: `models/audit/audit_event.go` `ToOrders` orders by `timestamp_unix` then `id` (stable tiebreaker, as `docs/guidelines-backend.md` requires). `services/audit/export.go` `WriteEventsAsJSON` writes NDJSON from a slice; it needs an iterator to avoid loading the full result.

**Decision**: Page queries keep `ORDER BY timestamp_unix, id`. Export iterates rows with XORM `Rows`/`Iterate` in batches and writes each line as it reads. Existing index on `timestamp_unix` plus a composite index on `(scope_type, scope_id, timestamp_unix)` is added in the migration. Page limit default 100, max 1000 (spec Assumptions).

**Rationale**: Bounded memory and the 3 s first-page target over 10M rows depend on the time-range index.

**Alternatives considered**: Offset pagination only. Kept for compatibility with the existing UI, with keyset cursors in the API. (assumed)

## 11. Retention, purge and holds (FR-029..FR-034)

**Finding**: `services/cron/tasks_extended.go` already registers `delete_old_audit_events` with `setting.AuditRetentionPeriod()` (default 30 days, `RETENTION_DAYS`). `models/audit/audit_event.go` `DeleteOldEvents` deletes in one statement with no hold check.

**Decision**: Replace the unconditional delete with a batched purge (fixed batch size) that excludes events covered by an active hold (org, user, or time range, per spec Assumptions). Compliance mode default retention is indefinite (spec Assumptions); the existing `RETENTION_DAYS` default of 30 is not inherited when COMPLIANCE is on. Each run records one summary event (count removed, retention applied, count kept by holds, actor = system, per spec).

**Rationale**: Spec G4 and SC-007 require that no hold-covered event is removed.

## 12. Service accounts (FR-041, FR-042)

**Finding**: No service-account concept exists. `models/user/user.go` has `UserType` values (individual, organization, reserved, bot). Bots are a type, not an admin-flagged attribute.

**Decision**: Add a boolean `is_service_account` column on `user`, set only by site admins, with every change recorded as a change-control event (FR-041). Routine actions by flagged accounts are skipped at write time; catalog (privileged) actions are always recorded (FR-042, spec Assumptions).

**Alternatives considered**: Reuse `UserTypeBot`. Rejected: bots are created by the system and cannot be toggled by admins; the spec requires a site-admin flag.

## 13. Feature gate and configuration (FR-044)

**Finding**: `modules/setting/audit.go` defines `[audit] RECORD_OUTPUT` and `RETENTION_DAYS`. `custom/conf/app.example.ini` lines 566–580 document them. `docs/development.md` requires config changes to be reflected in `app.example.ini` and in the cheat-sheet docs repository.

**Decision**: Add `[audit] COMPLIANCE` (default false). When false, every new code path is skipped and existing behavior is unchanged. Document in `app.example.ini`; the docs-repository companion PR is a follow-up task.

## 14. Change-control events (FR-010, FR-034, FR-038, FR-041)

**Decision**: New catalog actions in `models/audit/action.go` for sensitive-field list change, retention change, hold placed and lifted, chain enabled or disabled, chain validation run, destination changed, service-account flag changed, and purge. Each message template is registered in the same file so `audit.Record` can render it.

## 15. Deferred and out of scope

- Unauthenticated read traffic, APM and a SIEM (spec Out of scope).
- Retroactive redaction or rewriting of stored events (breaks the chain).
- Catalog expansion beyond the security-relevant set (1.30 scope, spec Assumptions); only completeness gaps from the review are added.
