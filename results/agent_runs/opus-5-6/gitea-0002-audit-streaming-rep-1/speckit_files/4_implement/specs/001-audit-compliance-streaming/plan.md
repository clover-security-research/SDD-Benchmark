# Implementation Plan: Audit Log & Compliance Streaming

**Branch**: `001-audit-compliance-streaming` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-audit-compliance-streaming/spec.md`

## Summary

Extend the existing audit log (`models/audit`, `services/audit`) with an opt-in **compliance mode** that makes it complete, redacted, tamper-evident, retained under control, queryable per organization, and streamed to a SIEM.

The design rests on one mechanism: **events are written immediately before the commit of the transaction that makes the change**. `audit.Record` buffers a redacted event on the transaction; a new pre-commit hook in `models/db` locks a single chain-head row, assigns each event the next sequence number and an HMAC over its content and the previous HMAC, and inserts it.

| Property | How the mechanism provides it |
|---|---|
| No change without its event (FR-007) | A failed audit write fails the commit |
| No fork in the chain (FR-040) | The head row serializes writers on every node and CLI process |
| No deadlock from the chain lock | It is always the last lock taken, and is held only until commit |
| Reliable delivery (FR-026) | Sequence order equals commit order, so a cursor can never skip a late commit |

Actions that cannot be refused fall back to a durable file spool. Decisions and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`); Go HTML templates, with TypeScript only where existing `fetch-action` behavior is not enough

**Primary Dependencies**: XORM 1.4, chi, urfave/cli v3, `modules/egress`, `modules/secret`, `modules/globallock`, `modules/graceful`, `services/cron`, `services/mailer`. `github.com/google/uuid` moves from indirect to direct; no other new dependency

**Storage**: Existing Gitea database (SQLite, PostgreSQL, MySQL, MSSQL); spool and anchor files under `APP_DATA_PATH/audit`; integrity key in server configuration

**Testing**: `go test` with testify and `models/unittest`; `tests/integration` on all supported databases; migration tests; one Playwright test

**Target Platform**: All platforms Gitea supports, single node or cluster

**Project Type**: Server-rendered web application with REST API and CLI

**Performance Goals**: Recording adds ≤100 ms at p95 (SC-011); first page by organization and time ≤2 s at 10M events (SC-010); 99% of events delivered within 60 s (SC-004)

**Constraints**: Unchanged behavior on instances that never enable compliance mode (FR-048); memory use of export, purge and verification independent of log size; no outbound connection outside the instance egress policy

**Scale/Scope**: 10M events; about 150 existing record call sites to review, plus the gaps in the [inventory](./contracts/action-inventory.md); 7 new tables, 1 migration, 4 API endpoints, 2 CLI commands, 2 settings areas

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The binding rules in `AGENTS.md` and `docs/` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Dependencies flow `cmd → routers → services → models → modules` | PASS | PASS: the hook in `models/db` knows nothing about audit; `services/audit/compliance` and `services/audit/stream` are separate packages so that `services/audit` need not import the mailer |
| Extend what exists instead of duplicating it | PASS | PASS: same event table, action names, pages and cron task |
| Prior art checked in GitHub and GitLab | PASS | PASS: research R11, R13 |
| API v1 conventions: GitHub paths where possible, `page`/`limit`, `X-Total-Count`, structs, swagger | PASS | PASS: `/orgs/{org}/audit-log` matches GitHub; differences are explained in the contract |
| Migrations only when needed | PASS | PASS: one, for new columns and tables; no event is rewritten |
| No code for theoretical edge cases | PASS | PASS: each mechanism traces to a requirement; omissions are listed in R16 |
| Fewest, fastest tests; unit tests preferred | PASS | PASS: one table-driven inventory test instead of one per action |
| New options documented | PASS | PASS: `app.example.ini`, plus a companion docs PR |

## Architecture

### Recording

```text
service opens db.WithTx
  ├─ changes its rows
  ├─ audit.Record(ctx, action, scope, fields…)
  │     inventory allow-list → old/new values → redact → truncate → buffer on tx
  └─ pre-commit hook: UPDATE audit_chain_state (row lock) → assign seq + MAC → INSERT
COMMIT ── failure: everything rolls back, the user sees "audit log unavailable"
after commit: wake the stream dispatcher
```

- `Record` keeps its signature. With compliance mode off it takes today's code path.
- **Most of the work is at the call sites.** Many events are recorded after commit or from `services/audit/notifier.go`. Those for privileged actions must move into the transaction that makes the change.
- An `atomic` action recorded outside a transaction panics in development and tests (`setting.PanicInDevOrTesting`). In production it is spooled and logged, so it is never lost silently.
- **File system effects inside a transaction need compensation.** `transferOwnership` and repository rename move directories before commit, and their existing rollback runs before the hook can fail. The callers must undo the move when `WithTx` itself returns an error.
- `DeleteRepositoryDirectly` commits and then deletes files, so its event belongs inside that transaction. `RecordScopedByID` drops the event when a lookup fails and must record the IDs instead.

### Reading

One function, `audit.ResolveAccess(ctx, doer, requestedScope)`, returns the permitted scope or an error. Web, API and export all use it, and `FindEvents` in compliance mode accepts only its result. Every event passes through `audit.Present`, which applies the current redaction rules, before being displayed, returned, exported or streamed.

### Streaming

A dispatcher runs one worker per destination. A worker holds a global lock named after its destination, reads events after its cursor, sends a batch, and advances the cursor only when delivery is confirmed. Workers share no queue, so a slow destination cannot delay another.

### Retention

The existing `delete_old_audit_events` task keeps its name. On an instance that has ever enabled compliance mode it calls the hold-aware purge; otherwise it runs today's code.

## Project Structure

### Documentation (this feature)

```text
specs/001-audit-compliance-streaming/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── action-inventory.md   # actions, modes, permitted fields
│   ├── event-format.md       # JSON, checkpoint, HTTPS and syslog formats
│   ├── rest-api.md           # query and export
│   ├── web-ui.md             # pages, forms, permissions, notifications
│   └── config-and-cli.md     # app.ini, cron, commands
└── tasks.md                  # created by /speckit-tasks
```

### Source Code (repository root)

```text
models/db/context.go                  # BeforeCommit hook, run by WithTx and TxContext
models/audit/
├── audit_event.go                    # new columns, filters, keyset iteration
├── inventory.go                      # new: action → mode, target key, permitted fields
├── chain.go                          # new: head row, canonical encoding, MAC
├── policy.go  hold.go  purge.go      # new: retention state, holds, purge ranges
├── destination.go                    # new: destinations and final notices
└── sensitive_field.go                # new: site additions
models/user/user.go                   # IsServiceAccount
modelmigration/v29/v370.go            # columns and tables (next free number at merge time)
modules/setting/audit.go              # new [audit] options and startup validation
modules/egress/policies.go            # reuse NewSecurityPolicy; no new policy
modules/private/, modules/ssh/, cmd/{serv,hook}.go   # client IP for Git over SSH
modules/structs/audit.go              # API types

services/audit/
├── event.go  scoped.go  notifier.go  # buffer on tx; privileged actions leave the notifier
├── recorder.go                       # new: pre-commit flush
├── spool.go                          # new: durable fallback and gap entries
├── redact.go                         # new: field names, content patterns, Present
├── access.go                         # new: ResolveAccess
├── export.go                         # keyset export with completeness and access re-check
├── verify.go                         # new: verification, checkpoints, anchor
├── compliance/                       # new: startup state, policy, holds, purge, notices
└── stream/                           # new: dispatcher, https, syslog, health, format

routers/web/admin/audit*.go           # Admin → Audit
routers/web/org/setting/audit*.go     # Org → Audit
routers/web/shared/audit/             # shared filters, listing, destination forms
routers/api/v1/admin/audit.go
routers/api/v1/org/audit.go
cmd/admin_audit.go                    # verify, acknowledge
cmd/generate.go                       # AUDIT_INTEGRITY_KEY
services/cron/tasks_extended.go
services/mailer/mail_audit.go
templates/{admin/audit,org/settings,shared/audit,mail/audit}/
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/integration/audit_compliance_test.go, api_audit_test.go, audit_stream_test.go
tests/e2e/audit.test.ts
```

**Structure Decision**: Keep Gitea's layered layout and extend the existing audit packages. Subpackages of `services/audit` are added only where they prevent an import cycle, because nearly every service imports `services/audit`.

## Delivery Order

Each step can be reviewed and merged on its own, and nothing changes for existing users until compliance mode is enabled.

| Step | Content | Stories | Depends on |
|---|---|---|---|
| 1 | Settings, migration, commit hook, chain, spool, redaction, inventory | Foundation | – |
| 2 | Move privileged call sites into transactions, by area; add missing actions; sign-ins; service account mark; SSH client IP | US1 | 1 |
| 3 | Access resolution, filters, API, export, Admin and Org audit pages | US2 | 1 |
| 4 | Destinations, HTTPS and syslog delivery, health, notifications | US3 | 1, 3 |
| 5 | Policy, holds, waiting periods, purge | US4 | 1; notifications from 4 |
| 6 | Verification, checkpoints, anchor, acknowledgement, CLI | US5 | 1; purge ranges from 5; checkpoints from 4 |
| 7 | Organization destinations | US6 | 4 |

The chain and its MACs are in step 1, not step 6: events recorded without them can never be verified later. Compliance mode must not be advertised as usable until steps 1–6 are complete, since enabling it earlier would give a false assurance.

## Test Strategy

| Concern | Test |
|---|---|
| Inventory (SC-001, SC-002) | One table-driven integration test performs every inventoried action with marker secrets, and asserts exactly one event and no marker in stored, API, export or stream output. It fails if an inventory entry has no case |
| Refusal (FR-007) | Unit test: make the audit insert fail and assert rollback. Cover transfer and rename explicitly, checking the directory is moved back |
| Access (SC-003) | Table of role × scope × filter × token, compared with an independently computed expected set |
| Chain (SC-006) | Unit test per alteration type on a small log; concurrent writers on every supported database |
| Retention (SC-007) | Overlapping holds, waiting periods, hold placed during purge, compliance mode turned off |
| Delivery (SC-005) | Fake receivers with an injected clock instead of a real 72-hour outage |
| Egress (SC-008) | Forbidden address on save, test, probe, delivery, redirect and DNS change; assert the listener saw no connection |
| Performance (SC-010, SC-011) | Benchmarks beside `BenchmarkInsertEvent`; the 10M-row check is run manually and its results recorded in the PR |

## Risks

| Risk | Mitigation |
|---|---|
| A privileged call site is missed | Inventory test, the panic outside a transaction, and security review of the inventory |
| Commits recording events are serialized instance-wide | The lock is held only for the insert and commit; measure in step 1 before moving call sites |
| Losing the integrity key makes old events unverifiable | Documented backup requirement; startup refuses a changed key until an operator acknowledges it |
| Scope against the 5 February 2027 freeze | Step 2 is the largest and splits by area. If time runs short, step 7 (P3) is deferred first |
| Redaction by content can hide harmless values, such as commit hashes shaped like tokens | Accepted: a false positive loses detail, a false negative leaks a credential |

## Decisions Needing Security Review

1. Successful password authentication on individual API and Git requests is not recorded as a sign-in; failures always are (research R8).
2. `read:organization` is sufficient for the organization audit API, as for organization webhooks (R11).
3. Reaching the chain key and the database together defeats local verification; only the external checkpoints then reveal tampering (R3).

Decisions made while generating the tasks:

4. Deferred events recorded inside a transaction are written after it commits, and spooled if that fails, so they never refuse the action.
5. Sign-ins through `autoSignIn`, account activation and OAuth2 are recorded as well, beyond the paths named in R8.
6. Package visibility has no setting of its own, so there is no action for it.

Decisions made while implementing:

7. **Retention**: raising the operator minimum raises the retention in force. Lowering it again changes nothing by itself; a site admin has to shorten the retention, with the usual reason and wait. The value from before the raise is not remembered.
8. **State events** at which compliance mode was turned on or off are never purged. Otherwise held, unlinked events of an "off" interval would look inserted.
9. **Acknowledgement** covers only lost events at the end of the log, a lost head and a changed key. An edited or deleted event in the middle can't be acknowledged and fails every later verification. An event about a changed key contains the fingerprint of the previous key.
10. **Startup** does not refuse a restored backup. It logs an error and records `audit:gap` until the loss is acknowledged. It does refuse to start if the chain head is missing while linked events exist. Several nodes starting at once can record a "possible" gap.
11. **Verification** takes no lock while reading. A process still running without compliance mode after another has turned it on records unlinked events, which are then reported as inserted: stop all processes before changing the mode.
12. **Failed sign-ins** name the account only if it exists. Unknown names are not recorded.
13. **Destinations**: testing one is not recorded. The first successful delivery is recorded but not announced. Changing only the path or type of the address requires the credential again. An organization cursor more than 1,000 events behind without matching events skips to the head.
14. **Export** stops when its reader loses the permission, but not when only the access token is revoked during the export.
15. **Whole-organization holds** are recorded in the scope of the organization, so its owners see the event without the reason. Partial holds are visible to site admins only.

Known limits of what is recorded:

- Not recorded: webhook name, branch filter and content type; mirror intervals and changes of only the credential of a pull mirror; default branches changed by a mirror sync; default webhooks copied to new repositories; collaborators removed automatically from allow lists; letter-case renames; overwritten container tags, failed Cargo rollbacks and deletion of packages without versions; the initial runner token from the environment and the automatic removal of ephemeral runners; SSH and GPG key verification; deactivation of a corrupted authentication source.
- A changed webhook path is recorded as changed without its value. OAuth2 redirect addresses are reduced to scheme and host, so a changed path isn't visible.
- Changing the visibility of an organization through the API is recorded as `user:visibility:update` in the organization scope. Deleting a team records no event per member. Changes of a team's visibility or description are recorded without details.
- Repository creation is recorded when the row is inserted. If the creation fails afterwards, a deletion by the system follows.
- A refused repository deletion has already closed its pull requests and sent its webhook. A refused `repo.private` push option is only logged.
- Edits and merges in the web interface run Git hooks which report the address `127.0.0.1`.
- Configuration changes contain values only for three settings known not to be sensitive.

## Measurements

Taken on a shared, heavily loaded machine, so the tail values are noisy.

| Criterion | Result |
|---|---|
| SC-010 | PostgreSQL, 10 million events, one organization and month: 0.5 ms for an organization with 2 million events, 1.3 ms for one with 10,000 events; 22 ms including planning and transfer. The pages don't count all matches |
| SC-011 | PostgreSQL, 20 writers with 300 ms between actions: linking adds about 2 ms at the median. The 95th percentile was 20 to 118 ms with and 21 to 150 ms without linking. With no pause between actions it is 89 to 165 ms |
| SC-004 | All events of a healthy destination arrive well within 60 seconds in `TestDeliveryTime` |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Pre-commit hook in `models/db` | Atomic recording without holding the chain lock for whole transactions | Writing at the `Record` call holds the lock during long operations and can deadlock; sealing in the background leaves recent events unprotected |
| File spool besides the database | FR-007 requires durable retention when the database is unavailable | Logging the failure, as today, loses the event |
