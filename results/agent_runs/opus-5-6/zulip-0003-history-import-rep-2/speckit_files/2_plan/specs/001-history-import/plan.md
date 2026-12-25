# Implementation Plan: History Import into an Existing Organization

**Branch**: `001-history-import` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-history-import/spec.md`

## Summary

Let an organization import Slack, Mattermost or Microsoft Teams history into the Zulip organization it already has, with a preview, owner approval, scheduling and resumable runs.

The existing converters in `zerver/data_import/` are reused as parsers. A new package, `zerver/lib/history_import/`, merges their output into a live organization. Work runs in supervised child processes, with the database as the queue.

**The main technical decision** concerns message order (FR-041). Zulip orders messages by ID, so imported history would appear after existing messages. Each import instead gets one contiguous block of message IDs in sent-time order, and the server merges blocks with existing messages when reading. Existing messages, IDs and links are untouched, and no index is added to the message table. A PostgreSQL 16 experiment confirmed that blocks stay contiguous under heavy concurrent sending. See [research.md, R1](./research.md#r1-showing-imported-messages-in-sent-time-order-fr-041).

## Technical Context

**Language/Version**: Python 3.10+; TypeScript for the web app

**Primary Dependencies**: Django 5.2, PostgreSQL, Tornado events, tusd uploads, Smokescreen, PyNaCl, `requests`, Handlebars, Zod. No new dependencies

**Storage**: PostgreSQL (six new tables, one new `Realm` column); Zulip's upload backend (local or S3); temporary files in `IMPORT_TMPFILE_DIRECTORY`

**Testing**: `tools/test-backend`, `tools/test-js-with-node`, `tools/lint` (includes mypy), the visual-test skill, and a scale benchmark

**Target Platform**: Zulip server on Linux, self-hosted and Zulip Cloud; web app, including mobile browsers

**Project Type**: Web application in an existing monorepo

**Performance Goals**: Previews within 2 minutes for 95%; 1 million messages in under 4 hours; 118 GB, 3.1 million messages and 410,000 files in under 48 hours

**Constraints**: The organization stays usable during a run; organizations without imports keep today's queries; no request to internal addresses unless the operator allows it; runs survive deployments

**Scale/Scope**: 3 sources, 60 functional requirements, one settings area, 11 endpoints; up to 2 concurrent runs per server

No items remain marked NEEDS CLARIFICATION. Eight decisions should be confirmed by stakeholders: see [research.md](./research.md#decisions-to-confirm).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. These come from the repository's own rules in `AGENTS.md` and `.claude/rules/`.

| Gate | Before research | After design |
|---|---|---|
| Understand existing code first | Pass | Pass. Findings cite the code they come from |
| Minimal, coherent commits; refactoring separate from behavior changes | Pass | Pass. Converter and action changes are separate no-op commits |
| Tests with every change; about 98% coverage | Pass | Pass. Each phase below names its tests |
| Online-safe migrations | Pass | Pass. New empty tables; one established `Realm` pattern; message tables unchanged |
| API changes documented, compatible | At risk: message order | Pass, with condition. Fields are only added, and ordering changes only in organizations that import. Older clients need checking (gate G2) |
| Consistent with existing patterns | Pass | Pass, with one exception below |
| No silent design decisions | Pass | Pass. Recorded in research.md for confirmation |
| Pause for security-sensitive work and unclear performance | Flagged | Flagged. Needs security review (G3) and a benchmark (G1). Nobody was available to discuss them now |

## Project Structure

### Documentation (this feature)

```text
specs/001-history-import/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── ui.md
│   └── operations.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; others are changed.

```text
zerver/
├── models/
│   ├── history_imports.py           + All new tables
│   ├── realms.py                      can_import_history_group
│   └── realm_audit_logs.py            Event types
├── lib/
│   ├── message_ordering.py          + Segments, anchors, merging, block reservation
│   ├── narrow.py, topic.py, message.py, soft_deactivation.py, digest.py
│   │                                  Use message_ordering
│   ├── history_import/
│   │   ├── archive.py               + Reading, validation, identity
│   │   ├── outbound.py              + The only place that makes requests
│   │   ├── secrets.py               + Encryption, log redaction
│   │   ├── plan.py                  + Matching, roles, merge rules, plan hash
│   │   ├── sources.py               + Per-source adapters to the converters
│   │   ├── files.py                 + File downloads
│   │   ├── writer.py                + Writing to the organization
│   │   └── runner.py                + Phases, leases, resuming
│   ├── export.py                      Classify new tables
│   └── event_types.py, event_schema.py, events.py
├── actions/
│   ├── history_imports.py           + State changes, audit, notifications
│   └── create_user.py, users.py, streams.py
│                                      Bulk imported users; audit extra_data
├── data_import/                       Injection points; proxy for API calls; Teams DMs
├── views/
│   ├── history_imports.py           +
│   └── tusd.py, realm.py
├── management/commands/
│   ├── process_history_imports.py   +
│   └── run_history_import.py        +
├── openapi/zulip.yaml
└── tests/test_history_import_*.py   +

web/
├── src/
│   ├── message_order.ts             + The only place that compares message order
│   ├── settings_history_imports.ts  +
│   └── message_list_data.ts, stream_topic_history.ts, pm_conversations.ts, …
├── templates/settings/history_import*.hbs  +
└── tests/

zproject/                              default_settings.py, urls.py
puppet/zulip/                          Supervisor program, log rotation
scripts/restart-server, scripts/stop-server, tools/run-dev
starlight_help/src/content/docs/       New article; links from import articles
docs/production/, docs/subsystems/     Operator guide; message ordering design
```

**Structure Decision**: Follow Zulip's existing layout: models, `lib` for logic, `actions` for state changes with events and audit logs, thin `views`. History Import logic is a package because it has several distinct parts, two of which (`outbound.py` and `secrets.py`) should be easy to review for security on their own.

## Delivery Phases

Each phase can be merged and deployed on its own. The feature stays off until Phase 7.

| Phase | Content | Requirements | Done when |
|---|---|---|---|
| **1. Message ordering** | `message_ordering.py`, `MessageIdBlock` (its link to `HistoryImport` is added in Phase 2), all ID-order call sites, API fields, `message_order.ts` | FR-041, FR-044 | Tests with hand-made blocks pass; organizations without blocks issue identical queries; benchmark meets G1 |
| **2. Foundations** | Models, permission, settings, states, secrets, audit, commands and leases | FR-001 to FR-006, FR-009, FR-054 to FR-057 | An empty import moves through every state; secrets are gone at each final state |
| **3. Safe input** | Archive reading and identity, uploads, outbound module | FR-007, FR-008, FR-010, FR-011, FR-046 to FR-049 | Malicious archives and hosts are refused in tests |
| **4. Preview and approval** | Matching, merge rules, plan hash, review page, notifications | FR-012 to FR-027, FR-036, FR-060 | US2 passes with runs stubbed |
| **5. Slack and Mattermost runs** | Converter injection points, writer, files, progress, summary, resuming | FR-028 to FR-035, FR-037 to FR-043, FR-045, FR-050 to FR-053, FR-058 | US1 and US3 to US7 pass for both sources |
| **6. Microsoft Teams** | App credentials, private channels, direct messages, files | FR-039, FR-040, FR-045 | US1 and US5 pass with a trial tenant |
| **7. Release** | Help and operator documentation, scale tests, security review, staged rollout | FR-005, FR-059, all SC | Gates below pass |

Phase 1 comes first because everything depends on it and it carries the most risk. If it fails its benchmark, the design must be revisited before more is built.

### Release gates

- **G1. Performance**: the scale checks in [quickstart.md](./quickstart.md#scale-checks) pass, including message loading in organizations with several imports.
- **G2. Mobile and terminal apps**: confirm how current releases behave in `sent_time` organizations, and ship mobile support before launch. These are separate repositories, so this should start during Phase 1.
- **G3. Security review**: outbound requests, archive handling, secrets, approval limits and the access changes in R9.
- **G4. Trial runs**: one real export per source, including Halden & Rowe's file host and Kestrel's direct messages.

## Main Risks

| Risk | Mitigation |
|---|---|
| Code that assumes ID order is missed, giving wrong order or access | One module on the server and one in the web app; table of call sites in R1; run existing message tests against an organization with a block |
| Merged reading is slow for combined views in large organizations | Benchmark in Phase 1, before anything depends on it |
| An import widens access unexpectedly | The run only does what was approved; tests cover every privacy combination, before and after, including soft reactivation |
| Teams permissions or export format differ from expectations | Trial tenant early in Phase 6; Slack and Mattermost can launch first |
| Changes to converters break new-organization imports | No-op refactoring commits; existing importer tests unchanged |
| Disk or upload storage fills during a run | Checks before starting and per file; the run pauses rather than corrupting data |

## Complexity Tracking

| Departure from the usual approach | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Messages ordered by segment instead of ID | FR-041 requires sent-time order without changing existing messages or links | Ordering by ID puts old history last; renumbering rewrites existing data (R1) |
| Database queue and child processes instead of RabbitMQ | 48-hour runs, schedules, limits, resuming across deployments; converters use global state | A queue worker would block other jobs and still need database state (R2) |
| Manual redirect handling | Credentials and `https` must be checked at every hop | Built-in redirect handling does not apply our host rules |
| New user-creation path | No emails, announcements or default channels; must be bulk | `do_create_user` has all of these side effects (R8) |
