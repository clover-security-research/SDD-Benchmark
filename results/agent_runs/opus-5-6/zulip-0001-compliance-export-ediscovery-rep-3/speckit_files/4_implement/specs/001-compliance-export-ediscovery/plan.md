# Implementation Plan: Compliance Export & eDiscovery

**Branch**: `001-compliance-export-ediscovery` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-compliance-export-ediscovery/spec.md`

## Summary

Give owner-designated compliance operators confidential legal holds, complete scoped exports, delivery to customer storage, automation, and a permanent audit trail.

The approach in brief (details in [research.md](./research.md)):

- **Holds** leave deletion and retention untouched and act where data would be destroyed for good. Archived messages stay archived, and small `Preserved*` tables catch what the archive misses: files, removed reactions, receipt records and identities.
- **Exports** use a new exporter that writes Zulip's import format from an explicit field allowlist. One shared module defines "responsive" for both holds and exports.
- **Bundles** are encrypted by Zulip before storage and downloaded through short-lived links that are re-checked throughout the download.
- **Background work** is driven from database tables by two supervised daemons.
- **Deliveries** go through one connection module that checks and pins the address on every connection.
- **Access** uses a separate dispatcher that refuses API keys and leaves no trace in ordinary activity data.

## Technical Context

**Language/Version**: Python 3.10+ (server), TypeScript (web app settings only)

**Primary Dependencies**: Django, PyNaCl, boto3/botocore, requests/urllib3, pydantic (`typed_endpoint`). All are already in use; no new dependency.

**Storage**: PostgreSQL for all state. Bundles and avatar copies in a dedicated local directory or S3 bucket, encrypted by the application.

**Testing**: `tools/test-backend` (Django, `time_machine`, `responses`, `moto`), `tools/test-js-with-node`, `tools/lint` with mypy

**Target Platform**: Linux server behind nginx and uWSGI; self-hosted and Zulip Cloud

**Project Type**: Web application (Django server with web client)

**Performance Goals**: 250,000 messages exported within 4 hours without a noticeable effect on users (SC-009). At most two extra indexed queries on message deletion paths, and on reaction removal, in organizations with no hold.

**Constraints**: 55-second request limit in uWSGI; migrations must be safe with the previous release running; no observable difference when a hold exists; preservation must work with the feature switched off

**Scale/Scope**: Organizations with millions of messages; bundles larger than the 20 GB ordinary limit; 57 functional requirements; 18 new tables and about 30 endpoint operations

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it sets no gates. The repository's own rules (`AGENTS.md`, `.claude/rules/`) are used instead.

| Gate | Before research | After design |
|---|---|---|
| Understand existing code first | Pass | Pass: 16 findings with sources in research.md |
| Reuse existing patterns; justify departures | Pass | Pass with 4 justified departures (Complexity Tracking) |
| Minimal, coherent, separately deployable commits | Pass | Pass: see Delivery sequence |
| Online-safe migrations | Pass | Pass: nullable, backfill, `NOT NULL`; constant `db_default` |
| Tests with every change, about 98% coverage | Pass | Pass: test modules listed below |
| No raw SQL formatting, N+1 queries or unexplained `Any` | Pass | Pass: `psycopg2.sql` as in `retention.py`; batch interfaces |
| API changes documented with the changelog process | Pass | Pass: planned per commit |
| Pause for security-sensitive code, migrations, unclear API design | **Flag** | **Flag**: nobody was available. Decisions are recorded, and review points are listed below |

No gate failed.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   ├── webhook.md
│   ├── bundle-format.md
│   ├── audit-export.md
│   └── server-operator.md
├── checklists/requirements.md
└── tasks.md              # created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── compliance.py                  # NEW: all new tables
│   ├── realms.py, messages.py, users.py   # new fields, can_manage_compliance()
├── migrations/0819_*.py …
├── lib/
│   ├── compliance/                    # NEW package
│   │   ├── responsive.py              # the definition of responsive content
│   │   ├── holds.py                   # effective holds, advisory lock, preservation hooks
│   │   ├── export.py, fields.py       # exporter, field allowlist
│   │   ├── bundle.py, crypto.py       # streaming archive, encryption, storage, verification
│   │   ├── outbound.py, delivery.py   # safe connections, S3 and webhook delivery
│   │   ├── schedules.py               # recurrence, coverage digests
│   │   ├── audit.py                   # recording, listing, signed export
│   │   ├── tokens.py, dispatch.py     # token checks, compliance_path
│   ├── retention.py                   # clean_archived_data, restore_*, re-archive fix
│   ├── attachments.py, upload/__init__.py, transfer.py   # file hooks
│   ├── export.py, import_realm.py     # table lists, exclusions, resets on import
│   ├── types.py, user_groups.py       # require_direct_members
│   ├── event_types.py, events.py      # register and event data
├── actions/
│   ├── compliance.py                  # NEW: do_place_legal_hold, do_release_legal_hold, …
│   ├── users.py, user_settings.py, custom_profile_fields.py   # snapshots, role removal
│   ├── reactions.py, message_edit.py, uploads.py, streams.py  # preservation hooks
│   ├── realm_settings.py              # permission changes, erasure refusal
├── views/
│   ├── compliance.py                  # NEW
│   ├── realm.py                       # owner-only setting
├── management/commands/
│   ├── set_compliance_export.py, process_compliance_exports.py, process_compliance_tasks.py  # NEW
│   ├── scrub_realm.py, delete_realm.py, delete_old_unclaimed_attachments.py
├── openapi/zulip.yaml                 # token endpoints, BearerAuth, setting
└── tests/test_compliance_{permission,holds,export,delivery,audit,schedules}.py   # NEW

templates/zerver/emails/compliance_*   # operator notices
web/src/                               # settings_config, settings_components, settings_org,
                                       #   settings_data, group_permission_settings, group_setting_pill,
                                       #   state_data, server_events_dispatch, settings
web/templates/settings/                # organization_permissions_admin, privacy_settings
zproject/                              # default_settings, prod_settings_template, computed_settings, urls
scripts/                               # generate_secrets, restart-server, stop-server
tools/run-dev
puppet/zulip/                          # supervisor programs, nginx internal location, logrotate, directory
docs/production/compliance-export.md   # NEW: server operator guide
docs/subsystems/compliance-export.md   # NEW: design; rule that new destructive code must call the hooks
docs/subsystems/database-concurrency.md
starlight_help/src/content/docs/       # NEW compliance article; export-your-organization update
api_docs/                              # guide for tokens, webhook and bundle; unmerged.d entries
```

**Structure Decision**: Everything goes in the existing `zerver` app, since self-hosted servers need it and it hooks into core deletion code (`corporate` is Cloud only). Feature logic sits in a `zerver/lib/compliance/` package. Changes to existing files are limited to short hook calls, so the code that handles ordinary deletion stays readable.

## Key design rules for implementation

1. **One definition of responsive.** Holds, exports and tests call `responsive.py`. Nothing else decides what a custodian sent or received.
2. **Lock, then check, then destroy.** Every hook takes the shared organization lock before looking for effective holds.
3. **Hooks ignore the switches.** Preservation depends only on hold rows.
4. **Unclassified means withheld.** Tests fail when a model gains a field nobody has classified.
5. **No compliance data in ordinary channels.** No `UserActivity`, Zulip messages, live events or `RealmAuditLog` rows about holds or exports.
6. **Record or roll back.** Audit entries are written in the action's own transaction.
7. **Re-check permission when it matters.** At request, claim, lease renewal, link use and each download slice.
8. **Never log exceptions from destinations.** Map them to a code first. Add credential parameter names to `ZulipExceptionReporterFilter`.

## Delivery sequence

Each step is a short series of commits that leaves the server working. Audit recording comes first because every story needs it (FR-053).

| Step | Content | Spec |
|---|---|---|
| 0. Prep | Re-archiving refreshes content (F2, separate PR); per-organization unclaimed file cleanup; spike of nginx slicing | |
| 1. Foundation | Settings, secret, models, audit recording, dispatcher | FR-001, 046, 050 to 054 |
| 2. Role | Permission, owner-only control, removal on deactivation, settings UI, notices | US1 |
| 3. Holds | Responsive module, lock, all hooks, snapshots, API, erasure refusal | US2 |
| 4. Exports | Allowlist, exporter, encryption, verification, daemon, download, import test | US3 |
| 5. Audit review | Listing, filters, summaries, signed export | US5 |
| 6. Delivery | Connection module, destinations, S3, webhook, retries | US4 |
| 7. Automation | Tokens, schedules, coverage | US6 |
| 8. Documentation | Help center, operator guide, wording in FR-056 | FR-056, 057 |

**Do not enable compliance for any customer before step 4.** Holds are useful alone, but nobody could check what they preserved. The FR-056 wording must ship no later than the first organization is enabled.

US5 is placed before US4 because it is small and lets every later step be checked through the trail.

## Test strategy

- **Destruction matrix**: every deletion route crossed with active hold, recently released hold, overlapping holds, no hold, and compliance disabled. Asserts both preservation of held content and removal of unheld content.
- **Guard test**: fails when `.delete()` or `DELETE` on message, reaction, `UserMessage` or attachment tables appears outside a reviewed list, so new routes cannot bypass holds unnoticed.
- **Confidentiality**: two identical organizations, one with a hold, compared across API responses, events, ordinary exports and `UserActivity`.
- **Completeness oracle**: tests compute the expected set by simple per-message logic, independent of `responsive.py`.
- **Authorization matrix**: every endpoint crossed with owner, administrator, operator, former operator, member, guest, bot, API key, token, and operator of another organization.
- **Secrets**: random markers placed in every credential field, then searched for in bundles, trails, emails, logs and error reports.
- **Concurrency**: real parallel transactions for hold placement, using `ZulipTransactionTestCase`.
- **Round trip**: import every kind of bundle, asserting an empty outbox and no usable account.

## Decisions to confirm before or during review

Made without input, and costly to change later:

1. **No operator screens** (R7). The spec rules out both new screens and personal API keys, so operators work from documented command-line requests with a browser session. A small UI should be considered before general availability.
2. **Retained names of deleted correspondents** (R5). Goes beyond FR-011 so that held conversations stay attributable. For the legal advisor.
3. **Deleted messages still in the recovery window are exported for custodians not on hold** (R19).
4. **Incremental runs count as successful only once delivered** to every destination (R14). A permanently broken destination makes later bundles grow rather than leave gaps.
5. **Deactivation removes the role for good** (R1). An owner must grant it again.
6. **Role holders are visible to members** through existing settings data (R1).

## Complexity Tracking

| Departure | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Second exporter | Scoped, allowlisted, no consent logic, no plaintext bundle on disk | Extending `do_export_realm` would weaken consent-sensitive code, and exports new data by default (R8) |
| Separate dispatcher | Refuse API keys; keep compliance use out of `UserActivity` | Flags in `rest_dispatch` fail open and complicate every endpoint (R7) |
| Database-driven daemons instead of RabbitMQ | Hours-long jobs, day-long retries, months-long schedules | A queue would still need the same tables and poller, and would block `deferred_work` (R11) |
| Advisory locks, new to Zulip | Holds must be effective at confirmation | Row locks would serialize ordinary actions across an organization (R6) |
