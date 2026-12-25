# Implementation Plan: Compliance Export & eDiscovery API

**Branch**: `001-compliance-export` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-compliance-export/spec.md`

## Summary

Give a dedicated compliance role the ability to preserve custodians' content, export it completely (including private channels and direct messages), deliver it to customer systems, and prove afterwards who did what.

The approach rests on five decisions, explained in [research.md](./research.md):

1. **Guard destruction, not deletion.** Zulip already moves deleted messages to archive tables before purging them. Holds act at the 11 places where content is really destroyed, so deletion looks the same to everyone (R1-R3).
2. **One definition of responsive content**, shared by holds, purges, exports and schedules (R4).
3. **A new allowlist-based bundle builder** in the existing export format, rather than another `RealmExport` type (R8).
4. **One outgoing transport** that checks and pins the address of every connection, for S3 as well as webhooks (R10).
5. **Compliance records kept separate** from the ordinary audit log, exports, activity data and messages, so holds are not disclosed (R7, R15).

## Technical Context

**Language/Version**: Python 3.10+ (server), TypeScript (web app), Puppet (deployment)

**Primary Dependencies**: Django 5.2, boto3/botocore, requests/urllib3, PyNaCl, pydantic. All already in use; no new dependencies

**Storage**: PostgreSQL; bundles in a private S3 bucket or local directory; Redis for rate limits; RabbitMQ for the job queue

**Testing**: `tools/test-backend` (Django, `responses`, `moto`, `time_machine`), `zerver/transaction_tests` for concurrency, `tools/test-js-with-node`, `tools/lint` including mypy

**Target Platform**: Zulip Cloud and self-hosted Linux servers

**Project Type**: Existing Django web service with a web client. API-first; the only UI is the role setting and explanatory text

**Performance Goals** (targets, not yet measured):

- Hold creation responds within 5 seconds for 100 custodians when no purge batch is running
- At most two added queries on guarded paths, and none on sending, reading or deleting messages
- Exports of up to 10 million messages or 500 GiB, one at a time per organization, in a separate worker

**Constraints**:

- Preservation is in force when a hold is confirmed, including against cleanup already running
- No partial result may be presented as complete
- Migrations must work while the previous release is running
- Guards must work even when the feature is turned off

**Scale/Scope**: 54 functional requirements; 19 new tables; 23 API endpoints; changes to retention, uploads, reactions, message moves, user deletion, user groups, import and request dispatch

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The project's own rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Understand existing code before changing it | Pass | Pass: R1 lists every destructive path found |
| Reuse existing patterns; avoid duplicating access control | Pass | Pass: one role predicate, one content resolver, one transport |
| Small, self-contained commits, each passing tests | Pass | Pass: phases below; preparatory fixes are separate |
| Tests for all server changes | Pass | Pass: see [Testing](#testing) |
| Online-safe migrations | Pass | Pass: see [data-model.md](./data-model.md#migrations) |
| API changes documented with a changelog entry | Pass | Pass: included in each phase |
| No silent product decisions | Pass, with follow-up | Pass, with follow-up: recorded in the spec and at the end of research.md |
| Pause for security-sensitive code and migrations | **Needs people** | **Needs people**: see below |

`AGENTS.md` asks for discussion before security-sensitive work, database migrations and changes across several subsystems. This feature is all three. Nobody was available during planning, so **the decisions listed in [spec.md](./spec.md#decisions-that-differ-from-the-prd) and [research.md](./research.md#decisions-needing-confirmation) need sign-off before Phase B is merged.** This does not block writing tasks.

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── bundle-format.md
│   ├── delivery.md
│   └── server-operator.md
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

New files:

```text
zerver/
├── models/compliance.py
├── lib/compliance/
│   ├── permissions.py           # Role predicate, view decorator, protected groups
│   ├── audit.py                 # Recording, filtering and exporting the trail
│   ├── responsive.py            # Definition of responsive content (R4)
│   ├── preservation.py          # Lock, guards, capture, release (R2, R3, R16)
│   ├── bundle.py                # Builder and field allowlists (R8)
│   ├── manifest.py              # Manifest and reconciliation
│   ├── storage.py               # Private storage and signed links (R9)
│   ├── outgoing.py              # Address-checked transport (R10)
│   ├── delivery.py              # S3 and webhook senders
│   ├── secrets.py               # Destination secret encryption (R11)
│   └── tokens.py
├── actions/compliance_{holds,exports,destinations,schedules,tokens}.py
├── views/compliance_{holds,exports,destinations,schedules,tokens,audit}.py
├── worker/compliance_exports.py
├── management/commands/{set_compliance_export_enabled,manage_legal_holds,process_compliance_jobs}.py
├── tests/test_compliance_*.py
└── transaction_tests/test_compliance_concurrency.py
templates/zerver/emails/compliance_notice.*
docs/production/compliance-exports.md
docs/subsystems/compliance-exports.md
starlight_help/src/content/docs/compliance-exports.mdx
```

Existing files changed:

| Area | Files | Change |
|---|---|---|
| Role | `zerver/models/realms.py`, `zerver/lib/types.py`, `zerver/lib/user_groups.py`, `zerver/actions/user_groups.py`, `zerver/actions/realm_settings.py`, `zerver/views/realm.py`, `zerver/views/user_groups.py` | New setting; owner-only membership |
| Group sync | `zerver/actions/create_user.py`, `zerver/lib/scim.py`, `zproject/backends.py` | Skip groups that confer the role |
| Preservation | `zerver/models/messages.py`, `zerver/lib/retention.py`, `zerver/actions/uploads.py`, `zerver/lib/attachments.py`, `zerver/lib/upload/__init__.py`, `zerver/actions/{reactions,message_edit,streams,users,realm_settings}.py`, `delete_old_unclaimed_attachments.py`, `delete_realm.py`, `scrub_realm.py` | Guards at the paths in R1 |
| Confidentiality | `zerver/decorator.py`, `zerver/lib/export.py` | No activity records; tables not exported |
| Authentication | `zerver/lib/rest.py`, `zerver/decorator.py`, `zerver/lib/rate_limiter.py` | `allow_compliance_token` flag and rate limit |
| Import | `zerver/lib/import_realm.py` | No outside contact for compliance bundles; reset role and enablement |
| Configuration | `zproject/{default,computed,dev,test_extra}_settings.py`, `zproject/prod_settings_template.py`, `zproject/urls.py`, `zerver/checks.py`, `zerver/apps.py`, `scripts/setup/generate_secrets.py` | Settings, routes, checks |
| Deployment | `puppet/zulip/manifests/app_frontend_{base,once}.pp`, `uploads-internal.conf`, `scripts/lib/check_rabbitmq_queue.py` | Optional worker, always-installed cron job, uncached nginx location |
| Web app | `web/src/{settings_config,settings_org,settings_components,group_permission_settings,state_data,server_events_dispatch}`, `web/templates/settings/{organization_permissions_admin,privacy_settings}.hbs`, `web/templates/start_export_modal.hbs` | Role setting; consent explanation |
| Documentation | `zerver/openapi/zulip.yaml`, `api_docs/`, `export-your-organization.mdx`, `docs/production/export-and-import.md` | FR-017, FR-054 |

**Structure Decision**: Follow Zulip's existing split into models, lib, actions and views. The library code forms a package, `zerver/lib/compliance/`, like `zerver/lib/upload/`, because it has several security-sensitive parts that should be reviewed separately.

## Delivery Phases

Each phase is one or more pull requests that can be merged and deployed on its own. The feature stays off by default throughout.

| Phase | Contents | Stories | Depends on |
|---|---|---|---|
| **A. Preparation** | Refresh archived content on conflict (R2). Extract the subscription-history logic from soft deactivation. No feature behavior | | |
| **B. Foundation** | Enablement, role and protected groups, audit log model and recording, activity suppression, role setting UI | US1 | A |
| **C. Holds** | Responsive content, lock, guards, release, hold API and commands, `process_compliance_jobs` cron command | US2 | B |
| **D. Exports** | Builder, manifest, reconciliation, worker, import changes | US3 | C |
| **E. Jobs** | Listing, storage, download, deletion, expiry | US4 | D |
| **F. Audit retrieval** | Trail API and export | US6 | B |
| **G. Delivery** | Transport, destinations, S3, webhook, retries | US5 | E |
| **H. Automation** | Tokens, then schedules | US7 | E, F; G for destinations |

D and E should be released together, since D alone gives no way to retrieve a bundle. **The first usable release is A through E.** F can proceed in parallel after B, and should ship soon after, because auditors need it to rely on the holds.

Documentation ships with each phase. The help center statement that members are not notified (FR-054) ships with C, when it first becomes true.

## Testing

Beyond the usual tests, these target the failures that would do the most damage:

| Risk | Test |
|---|---|
| A way of removing content is missed | One parameterized test runs every path in R1 with and without a hold (SC-002) |
| Wrong messages are exported | A data set covering every conversation type, membership change, move, history setting, soft deactivation and removal method, compared with a hand-written list (SC-001) |
| A credential leaks | Every credential column is seeded with a marker, then bundles, logs, audit exports and API responses are searched. Unclassified model fields fail the test (SC-003) |
| Access control is missed | A matrix of every endpoint against every kind of caller, built from the URL configuration so new endpoints are included (SC-004) |
| Internal addresses are reached | Unit tests for address checks, plus tests with a local TLS server for changing DNS, redirects and S3 region redirects (SC-005) |
| A hold races with cleanup | Two-connection tests |
| A hold is disclosed | Ordinary exports, events and responses compared with and without a hold |
| Import breaks | Every test bundle is imported and its counts compared with the manifest (SC-007) |

End-to-end scenarios are in [quickstart.md](./quickstart.md).

## Risks

| Risk | Mitigation |
|---|---|
| A new destructive path is added later without a guard | Stored files are guarded centrally in `zerver.lib.upload`. `docs/subsystems/compliance-exports.md` lists the rest, with a comment pointing to it in `retention.py` |
| Old servers run during a rolling deploy without guards | Keep the feature off until every process is updated |
| Long exports delay database vacuum | Size limits, one job per organization, and a note in the server documentation |
| Reassessing coverage at purge time is slow for large organizations | Runs in small batches at night, and only in organizations with a hold or schedule. Measure before release |
| Server operators rely on local encryption that is not real | The setting is an explicit declaration, and the documentation says Zulip cannot verify it |

## Complexity Tracking

No gate is violated. These choices add complexity on purpose:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate audit table | Ordinary exports include `RealmAuditLog`, and its rows are scrubbed on account deletion | Filtering it in each place that reads it would disclose holds the first time one is missed |
| Separate bundle builder | Export only what is responsive | Extending `do_export_realm` means removing data from "everything", where a mistake leaks |
| Custom outgoing transport | Address rules must cover S3 as well | Smokescreen is bypassed for boto3 and is not present in every deployment |
| Dedicated queue | Exports can take hours | Sharing `deferred_work` would delay everyday tasks |
| Coverage fingerprints | No gaps, including removed reactions and newly accessible history | Timestamps do not exist for these changes |
