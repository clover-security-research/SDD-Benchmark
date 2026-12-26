# Implementation Plan: History Import

**Branch**: `001-history-import` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

## Summary

Import managers bring Slack, Mattermost or Microsoft Teams history into an organization that already exists, after an owner approves an exact, named list of effects.

The approach has four parts:

1. **Order messages by sent time** in organizations with imported history. Message IDs stay as they are.
2. **Turn an archive into an immutable plan** without downloading all of it. Owners approve the plan's digest.
3. **Run the plan** in a dedicated worker, reusing the existing converters and a new stage that merges their output into the existing organization, exactly once.
4. **Provide the page, API and documentation** around this.

Part 1 is the riskiest and comes first. It has value only with this feature, but can be merged and tested alone.

## Needs confirmation

These do not block starting, but the first affects launch.

| # | Decision | Effect if changed |
|---|---|---|
| 1 | **Mobile and terminal apps show imported messages after existing ones until they ship their own update** (R1). FR-034 cannot be fully met from this repository | Schedule mobile work before the 2027-03-16 Cloud launch, or accept the gap |
| 2 | Existing members of a private Zulip channel who would see merged private source history are named in the preview (R11). The spec did not cover this | Always keep such channels separate |
| 3 | If the creator loses permission, the re-approving owner takes over (R13) | The import can only be cancelled |
| 4 | Teams messages outside reply chains use the Teams channel name as topic, not `imported from Microsoft Teams` (R3) | One-line change; loses the channel name |
| 5 | Teams direct messages and private channels are not imported, because the existing converter does not support them (R3) | Separate converter project |
| 6 | The spec targets 13.0, but this checkout is developing 14.0 (R14) | Backport decision |

The spec's own eleven PRD changes also still need confirmation.

## Technical Context

**Language/Version**: Python 3 as supported by this checkout's `pyproject.toml`; TypeScript for the web app

**Primary Dependencies**: Django, psycopg2, Pydantic, `requests`, `cryptography`, tusd and Uppy, Handlebars. No new dependencies

**Storage**: PostgreSQL; existing upload backends (local or S3); `IMPORT_TMPFILE_DIRECTORY` for working files

**Testing**: `tools/test-backend`, `tools/test-js-with-node`, `tools/test-api`, `tools/lint` (includes mypy), Puppeteer for the main flow

**Target Platform**: Zulip Cloud and self-hosted Linux servers

**Project Type**: Existing web application (Django server and web client)

**Performance Goals**: 90% of previews within 2 minutes; 1M messages under 4 hours; 3.1M messages and 410,000 files within 48 hours; message fetch p95 within 1.5× of today for affected organizations

**Constraints**: No behavior or query change for organizations without imported history; members keep working during runs; no internal network access; at most two runs per server and one per organization

**Scale/Scope**: Archives over 100 GB, thousands of people, millions of messages; 53 functional requirements

No open NEEDS CLARIFICATION items. Decisions are in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template and sets no rules. The gates below come from `AGENTS.md`, this repository's governing document.

| Gate | Before research | After design |
|---|---|---|
| Understand existing code before changing it | Pass | Pass: findings cite the functions involved |
| Minimal, coherent commits; refactoring separate from behavior | Pass | Pass: see work packages |
| Independently useful fixes in separate PRs | Pass | Pass: two identified (P1, P2) |
| Reuse; no duplicated access checks | Pass | Pass: one permission function, existing channel checks, existing converters |
| Tests with each change | Pass | Pass |
| API changes follow the double-entry changelog | Pass | Pass: `tools/create-api-changelog` per API change; `API_FEATURE_LEVEL` is not edited |
| Pause for security, migrations, unclear performance | **Needs human review** | **Needs human review**: nobody was available, so review points are marked below |

No unjustified violations. The human reviews are required before merging the marked packages, not before starting.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── message-order.md
│   ├── operations.md
│   └── ui.md
└── tasks.md              # created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── history_imports.py              # new
│   ├── messages.py, realms.py, realm_audit_logs.py
├── migrations/
├── lib/
│   ├── message_order.py                # new: order key, anchors, visibility
│   ├── narrow.py, topic.py, message.py, message_cache.py, soft_deactivation.py
│   ├── import_realm.py                 # extract reusable helpers
│   ├── export.py                       # register tables
│   └── history_import/                 # new
│       ├── archive.py                  # range reads, safe ZIP reading, digests
│       ├── http.py                     # session, credential scoping, URL cleaning
│       ├── secrets.py                  # encryption
│       ├── sources/                    # slack.py, mattermost.py, microsoft_teams.py
│       ├── roles.py                    # FR-026 mapping
│       ├── plan.py                     # build, resolve, digest, combine
│       ├── files.py                    # downloads and ledger
│       ├── merge.py                    # writes
│       └── runner.py                   # claiming, leases, phases
├── data_import/                        # ConversionOptions, sidecars
├── actions/
│   ├── history_import.py               # new: state transitions, notifications
│   ├── create_user.py, users.py, streams.py   # audit context, bulk creation
├── views/
│   ├── history_import.py               # new
│   ├── tusd.py, message_fetch.py, message_flags.py, realm.py
├── management/commands/                # process_history_imports.py, history_import_stats.py
├── openapi/zulip.yaml
└── tests/                              # test_message_order.py, test_history_import_*.py

web/
├── src/
│   ├── message_order.ts                # new
│   ├── message_list_data.ts, message_events.ts, message_fetch.ts, fetch_status.ts,
│   │   stream_topic_history.ts, recent_view_data.ts, pm_conversations.ts, recent_senders.ts
│   └── settings_history_imports.ts     # new
├── templates/settings/
├── styles/
└── tests/

zproject/                               # settings, URLs
puppet/zulip/, scripts/, tools/run-dev  # worker processes
starlight_help/, docs/production/, api_docs/
```

**Structure Decision**: Follow the existing layout. Logic specific to the feature goes in `zerver/lib/history_import/`; database-changing operations with events go in `zerver/actions/`; ordering is a separate module because it is core messaging code.

## Design overview

```text
Upload or link ──> prepare worker ──> plan (immutable, digest)
                                        │  submit
                                        v
                         owner approves that digest
                                        │  time reached
                                        v
 run worker: check ─> fetch ─> convert ─> files ─> write batches ─> finish
               │                                      │
     anything different grants less       objects + provenance commit together
```

**Rules that keep this safe**

1. Nothing is granted unless it is in both the approved plan and the plan resolved at run time.
2. Every write commits together with its source key and a lease check.
3. Secrets are attached to a request in one function, by exact host.
4. Every outbound request goes through the proxy, or is refused.
5. Export content is untrusted: never a path, never unescaped, and rendered by the normal Markdown processor.

**Order of writes.** Accounts and roles, channels, subscriptions, then messages. Subscriptions must precede messages so that `event_last_message_id` makes later soft-deactivation backfills correct. Sent-time ordering is switched on immediately before the first message batch.

**During a run**, imported messages become visible as batches commit, without events. Open clients reload when the import completes.

## Work packages

Each package is one or more PRs, merged in this order. Everything stays behind `HISTORY_IMPORT_ENABLED` until H.

| Package | Content | Depends on | Review point |
|---|---|---|---|
| **P1** (separate PR) | Stop logging the Slack token in `import_slack_data`, and response bodies in `request_file_stream` | – | Security |
| **P2** (separate PR) | Send Slack and Microsoft Graph API calls through `OutgoingSession` | – | Security |
| **A. Message order** | `message_order.py`, index, realm fields, API parameter, `timestamp_us`; all server sites in R1 and R2; then `message_order.ts` and its callers | – | Migration, performance, API |
| **B. Foundation** | Models, permission setting, availability settings, audit types, encryption, state transitions | – | Migration, security |
| **C. Archives and plans** | Safe reading, HTTP layer, source adapters, roles, plan resolution, `prepare` worker | B, P2 | Security |
| **D. Converters** | `ConversionOptions`, sidecars, mentions, reply topics, exclusions | – | – |
| **E. Run** | Extract import helpers, bulk account creation, files, merge, runner, resume, cleanup | A–D | Security, performance |
| **F. API and page** | Endpoints, upload hook, events, settings page, Notification Bot messages | B, C; E for progress | API, design |
| **G. Operations and docs** | Supervisor, metrics, help center article, links from existing import articles, server docs | E, F | – |
| **H. Rollout** | Performance gates, security checks, partner rehearsals, enable by organization, then by default on Cloud | All, mobile release | Launch |

A, B and D can proceed in parallel. In A, ordering must be tested with interleaved, identical and one-microsecond-apart timestamps, before any importer exists, by creating messages directly.

**Smallest useful release** for the first design partner: P1, P2 and A–F for Slack uploads with immediate start. It is not a public release, but tests User Stories 1 to 3 on real data. Links and scheduling (User Story 4) then follow in the same packages.

## Requirement coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-005 | B, F; [rest-api](contracts/rest-api.md) |
| FR-006 to FR-011 | C, F; R4, R5 |
| FR-012 to FR-016 | C, F; [data-model](data-model.md) |
| FR-017 to FR-021 | B, E, F; R13 |
| FR-022 to FR-027 | C (`roles.py`, `plan.py`), E; R12 |
| FR-028 to FR-033 | C, D, E; R3, R11 |
| FR-034 | **A** and external mobile work |
| FR-035 to FR-038 | D, E; R2, R10 |
| FR-039 to FR-044 | C (`http.py`), E (`files.py`); R6, R7 |
| FR-045 to FR-051 | B, E, F; R8, R9 |
| FR-052, FR-053 | G |
| SC-001, SC-003, SC-004 | Measured after launch with FR-052 data and support tickets |
| SC-002, SC-005, SC-006, SC-007 to SC-010 | [quickstart](quickstart.md) gates and scenarios |

## What could go wrong

| Risk | Early sign | Response |
|---|---|---|
| Sent-time queries are slow for users with few messages | Benchmark gate in A | Tune the query first; if that fails, evaluate a denormalized date on `UserMessage` before building E |
| An ID comparison is missed in the web app | Messages jump or duplicate while scrolling | Audit every site listed in R1; property tests on `MessageListData` with shuffled IDs |
| Mobile update is late | Not scheduled by the end of January | Delay the Cloud launch or accept and announce the limitation |
| Partner files need sign-in and do not download | Tests with partners in package C | List as not imported; partners fetch them separately |
| Converter memory at 3.1M messages | Measure in D | Stream Mattermost posts from disk |
| Dates are tight: partners 2027-02-01 | A not merged by mid-January | Start partners with Slack uploads only |
| A completed import must be undone | – | Out of scope; provenance makes a manual cleanup possible, and docs recommend a backup first on self-hosted servers |

Turning the feature off stops new and scheduled runs. It does not change ordering for organizations that already have imported history, since they need it permanently.

## Complexity Tracking

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| Second message order | FR-034 | Renumbering live messages breaks links and is unsafe during use (R1) |
| New worker processes | Runs last up to 48 hours and must resume | The shared queue would block exports and restart from the beginning (R8) |
| Provenance row per message | FR-038 and exactly-once writes | An ID range is not contiguous while members are sending messages |
| Encrypted fields | FR-050 | Plain columns appear in backups and support queries |
