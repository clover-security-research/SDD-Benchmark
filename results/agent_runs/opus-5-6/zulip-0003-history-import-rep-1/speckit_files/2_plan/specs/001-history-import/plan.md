# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

## Summary

Let owners, and people they trust, import Slack, Mattermost and Microsoft Teams history into an organization that is already in use.

Existing converters turn the source into Zulip's format. A new writer merges the result into the live organization in small, repeatable batches. A supervised daemon builds previews and runs imports. An owner approves a specific preview, and that preview is an upper limit on role and access changes.

Two findings shape the plan:

1. **Zulip sorts messages by ID, and imported messages can only get the newest IDs.** We therefore add sent-time ordering, `(date_sent, id)`, for organizations with imported history. This comes first, and other clients must adopt it ([research R1](research.md)).
2. **The existing importer cannot be pointed at a live organization.** It creates the organization, and its caller deletes that organization on failure. We reuse converters and stateless helpers only ([research R4](research.md)).

## Decisions to confirm

Made without a stakeholder available. The first two are the most expensive to reverse.

| Decision | Why it needs confirmation |
|---|---|
| Order by sent time instead of renumbering existing messages | Mobile and terminal apps show imported messages last until they are updated in their own repositories |
| New index on `zerver_message` | Large on Zulip Cloud; benchmarked first |
| Target `main` (14.0-dev) | The spec mentions 13.1, which would need a backport with migrations |
| Implement Teams DMs and private channels, which the converter currently skips | Required by FR-043 and FR-051, but new converter work with few samples |
| Teams needs an app's client ID and secret, not a pasted token | Tokens expire in about an hour |
| Message *text* changed in a linked archive after approval may go undetected | FR-008 forbids reading the full archive earlier. Roles, access and accounts are fully protected ([research R10](research.md)) |
| Public source channels merge into web-public Zulip channels, with a warning | Follows FR-044, but publishes internal history on the internet |
| Allowing an internal host allows it for all outgoing requests | Existing Smokescreen behavior; documented for administrators |

## Technical Context

**Language/Version**: Python 3.10+ with strict mypy; TypeScript for the web app

**Primary Dependencies**: Django, PostgreSQL, Tornado events, tusd, `requests` through `OutgoingSession`/Smokescreen, PyNaCl; Handlebars and Zod in the web app. No new dependencies.

**Storage**: PostgreSQL (six new tables; changes to `Realm`; one `Message` index); existing local or S3 upload backends; temporary space in `IMPORT_TMPFILE_DIRECTORY`

**Testing**: `test-backend`, `test-js-with-node`, Puppeteer, `test-migrations`; [quickstart.md](quickstart.md) for real proxy and scale tests

**Target Platform**: Zulip servers on Linux: Zulip Cloud and self-hosted, including multi-host

**Project Type**: Web application (Django backend, TypeScript frontend) with a background daemon

**Performance Goals**: preview within 2 minutes for 90% of imports, including archives over 100 GB; 1 million messages in 4 hours; 3.1 million messages and 410,000 files in 48 hours

**Constraints**: no downtime or noticeable slowdown; two runs per server and one per organization; no full copy of a linked archive before the run; no behavior or performance change for organizations without imports; migrations safe with the previous release running

**Scale/Scope**: 118 GB archives, 2,300 people, 3.1 million messages, 410,000 files; 70 functional requirements

There are no unresolved unknowns; see [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it defines no gates. The binding rules in `AGENTS.md` and `.claude/rules/` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Understand existing code first | Pass | Pass: claims cite the code read |
| Minimal, coherent commits; moves separate from changes | Pass | Pass: see Delivery |
| Reuse over duplication, especially for access control | Pass | Pass: existing permission, role, attachment and proxy code; one access helper |
| API changes documented and compatible | Pass | Pass: opt-in parameter; `ZF-` changelog fragments |
| Safe migrations | Pass | Pass: `db_default`, three-step group setting, concurrent index |
| Tests with state assertions; high coverage | Pass | Pass: test plan in research R15 and quickstart |
| No silent product decisions | Pass | Pass: listed under "Decisions to confirm" |
| Pause for security, migration, multi-subsystem and performance changes | **Applies** | **Applies**: gates G1–G4 require maintainer review |

No violations need justification. Complexity Tracking records the parts most likely to be questioned.

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── message-order-api.md
│   ├── history-imports-api.md
│   ├── operator-interface.md
│   └── ui.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── history_imports.py              # new: all new models
│   └── realms.py, messages.py, users.py, realm_audit_logs.py
├── migrations/                         # 0819 onwards
├── lib/
│   ├── message_order.py                # new: sent-time position, filters, ordering
│   ├── narrow.py, topic.py, message.py, message_cache.py, soft_deactivation.py
│   ├── import_realm.py                 # helpers extracted; behavior unchanged
│   ├── export.py                       # new tables
│   └── history_import/                 # new package
│       ├── access.py                   # who may do what
│       ├── secrets.py                  # encryption, redaction
│       ├── http.py                     # every outgoing connection
│       ├── archive.py                  # range reader, validation, identity
│       ├── preview.py                  # metadata readers, counts, warnings, digest
│       ├── people.py, channels.py      # mapping and the approved ceiling
│       ├── files.py                    # download and store
│       └── apply.py                    # batched writer
├── actions/
│   ├── history_import.py               # new: state transitions, notifications, audit
│   └── message_edit.py, message_delete.py, message_send.py, streams.py
├── data_import/
│   └── slack.py, mattermost.py, microsoft_teams.py, import_util.py  # opt-in options
├── views/
│   ├── history_import.py               # new
│   └── realm.py, message_fetch.py, tusd.py
├── management/commands/
│   ├── process_history_imports.py      # new: daemon
│   ├── history_import_stats.py         # new
│   └── make_history_import_fixture.py  # new: development only
├── checks.py                           # Teams credential host check
├── openapi/zulip.yaml
└── tests/
    ├── test_history_import.py          # new
    ├── test_message_order.py           # new
    └── fixtures/history_import/        # new

web/
├── src/
│   ├── message_order.ts                # new: single comparator
│   ├── settings_history_import.ts      # new
│   └── message_list_data.ts, fetch_status.ts, message_fetch.ts,
│       stream_topic_history.ts, pm_conversations.ts, recent_view_data.ts,
│       recent_view_ui.ts, inbox_ui.ts, … (full list in research R1)
├── templates/settings/history_import_admin.hbs   # new, with partials
├── tests/                              # node tests
└── e2e-tests/history-import.test.ts    # new

zproject/          default_settings.py, computed_settings.py, prod_settings_template.py, urls.py
scripts/           setup/generate_secrets.py, restart-server, stop-server
puppet/zulip/      supervisor and logrotate templates
tools/run-dev
starlight_help/    new article; updates to the four import articles; settings link
docs/              production/deployment.md; new subsystems/history-import.md
```

**Structure Decision**: Follow Zulip's existing split between models, actions, views and lib. The feature's logic is in one package, `zerver/lib/history_import/`, like `zerver/lib/upload/`. Outgoing connections, access checks and secret handling each have a single module, so each can be reviewed in full.

## Design

### A run, step by step

1. **Claim** a due import with a lease, if capacity allows.
2. **Recheck** the feature setting, approver, manager, licenses, link and disk space. Nothing has been written yet.
3. **Download** the archive with resumable range requests. Verify its identity. A mismatch voids the approval.
4. **Convert** to Zulip's format, without excluded channels.
5. **Download files** directly to upload storage, recording each result.
6. **Write**, resolving current state against the approved ceiling:
   1. accounts; new ones start with a role no higher than Member
   2. channels, emoji, then subscriptions
   3. messages in batches, each in one transaction with rows, reactions, attachments and import records
   4. first message IDs, subscriber counts, channel activity and the visible-message cutoff
   5. approved role increases last, so a failed run does not leave people with raised roles
7. **Finish**: send account, channel and subscription events; reload web clients if ordering changed; write the audit entry and summary; notify people; delete secrets and working data.

A failure before step 6 leaves the organization's conversations, people and access untouched. After that, the import is `failed` and can be resumed; the message says what was already written.

### Security properties and where they are enforced

| Property | Enforced in |
|---|---|
| Only permitted people act, checked every time | `access.py`, used by views and tus hooks |
| What runs is what was approved | digest and database constraint; identity check in step 3; ceiling in step 6 |
| No access to a private channel through a name | channel table in [data-model.md](data-model.md); confirmer rechecked at run time |
| No internal connections | Smokescreen; `http.py` refuses to run without it |
| Credentials go only to the source | exact-host rule in `http.py`, at each redirect |
| Hostile archives | `archive.py` limits; normal Markdown rendering and `sanitize_name` |
| Secrets do not leak | separate encrypted table, write-only API, fixed error texts, log filter |
| Forged authorship can be traced | `HistoryImportMessage`, archive hash and audit log |

## Delivery

Each stage is one or more PRs, and each is mergeable alone. The feature stays off until stage 6. `[ai]` title prefixes and personal review by the submitter apply, per `AGENTS.md`.

| Stage | Contents | Stories |
|---|---|---|
| 0 | Separate PR: stop logging the Slack token in `import_slack_data` | — |
| 1 | Sent-time order: helper, API, all sites in research R1, web comparator, limited plans. Tested by creating messages with old dates | 1 |
| 2 | Setting, permission, models, secrets, HTTP and archive modules, access | 3, 7 |
| 3 | Converter options, role maps, streaming; Teams DMs and private channels | 1, 3 |
| 4 | Preview, submit, approve, schedule, daemon, notifications | 2, 4 |
| 5 | Writer, soft-deactivation changes, files, resume, summary | 1, 3, 5, 6 |
| 6 | Web pages, help center, operator documentation, scale and security validation, rollout | all |

Stages 2 and 3 can proceed alongside stage 1. Within stage 5, Slack is completed first, then Mattermost and Teams.

### Gates

| Gate | Before | Must be shown |
|---|---|---|
| G1 | merging stage 1 | Approach agreed with maintainers. On a large realm, sent-time queries are within 20% of ID-order p95. Index size accepted, or the index dropped because it is not needed |
| G2 | merging stages 2 and 4 | Security review of access, secrets, HTTP and approval |
| G3 | enabling for design partners (2027-02-01) | Quickstart 1–8 pass; 1-million-message test within 4 hours; no notable slowdown |
| G4 | general availability (2027-03-16) | Mobile release with sent-time order, or an explicit decision to launch with the limitation documented; 3.1-million-message test within 48 hours |

**Schedule risk**: G3 is less than six weeks after this plan. Stage 1 touches the most sensitive read path in the product and has external dependencies. If dates cannot move, limit the February milestone to Slack, uploads and web users.

### Rollback

Turning the feature off stops new work and pauses runs at the next batch. Imported data stays, as the spec excludes undoing imports. Sent-time order must remain available for any organization that has imported, so stage 1 cannot be reverted after the first import.

## Requirement coverage

| Requirements | Where |
|---|---|
| FR-001–005 | `can_import_history_group`, `access.py`, settings |
| FR-006–011 | archive, secrets, tus hooks, cleanup |
| FR-012–015 | `http.py`, Smokescreen, settings |
| FR-016–022 | `preview.py`, person and channel rows |
| FR-023–031 | `actions/history_import.py`, state table |
| FR-032–034 | ceiling in `people.py` and `channels.py`; audit attribution |
| FR-035–042 | `people.py`, converter role maps, announcement in UI |
| FR-043–049 | `channels.py`, `apply.py`, soft deactivation |
| FR-050–058 | converters, `apply.py`, `message_order.py`, `HistoryImportMessage` |
| FR-059–061 | `files.py`, `HistoryImportFile` |
| FR-062–069 | `archive.py`, daemon, `apply.py`, summaries, logs and stats |
| FR-070 | stage 6 documentation |

SC-001 and SC-003 are measured after launch, not by tests.

## Complexity Tracking

No gate is violated. These choices add complexity and have simpler alternatives that were rejected.

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Second message order | FR-053 | Renumbering alters existing message IDs and breaks links; ID order shows old messages as newest |
| New daemon | 48-hour runs, schedules, capacity limits, takeover after crashes | The shared queue would block exports and cannot schedule |
| Row per imported message | FR-057, FR-064 and duplicate detection | ID ranges cannot detect duplicates |
| New writer beside `do_import_realm` | must merge, resume and never delete the organization | Adding a mode to an 800-line function that assumes a new organization endangers both uses |
