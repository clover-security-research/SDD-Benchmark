# Implementation Plan: Compliance Export & eDiscovery API

**Branch**: `001-compliance-export-ediscovery` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-compliance-export-ediscovery/spec.md`

## Summary

Give a designated compliance team legal holds, complete scoped exports, delivery, automation and an audit trail,
without making them administrators.

- **Holds** guard the few places where Zulip permanently destroys content. Ordinary deletion is unchanged.
- **One definition of custodian content** drives both holds and exports. It uses subscription history, because
  `UserMessage` rows are missing for soft-deactivated users.
- **Exports** use a new builder with a field allowlist, writing the existing import format.
- **Delivery** uses its own guarded HTTPS client, because boto3 bypasses Zulip's outgoing proxy.
- **Tokens and audit records** are kept apart from ordinary API keys and `RealmAuditLog`.

Reasons and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.10+ (`requires-python`); TypeScript for the settings interface

**Primary Dependencies**: Django 5.2, Pydantic (`typed_endpoint`), psycopg2, `requests`, botocore (request signing
only), `cryptography`, `defusedxml`. All are already dependencies

**Storage**: PostgreSQL; uploads backend (local disk or S3) for bundles; RabbitMQ for work; Redis for rate limits

**Testing**: `tools/test-backend` with `time_machine`, `responses` and moto; `tools/test-js-with-node`; `tools/lint`
(includes mypy)

**Target Platform**: Self-hosted Zulip servers (Debian/Ubuntu, Docker) and Zulip Cloud

**Project Type**: Existing Django web service with a TypeScript web app

**Performance Goals**: Hold creation under 10 seconds for 1,000 custodians. In organizations without holds, at most one
extra indexed query at each destruction point. No measurable change in message sending

**Constraints**: 55-second web request limit; no plaintext bundle kept after a build; database snapshots held only while
reading rows; access changes effective within one minute

**Scale/Scope**: Organizations with tens of millions of messages; 1,000 custodians per hold or export; bundles of
hundreds of GB in 512 MiB parts; about 25 endpoints and 16 tables

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. The repository's `AGENTS.md` and
`.claude/rules/` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns; understand before coding | Pass | Pass. Deviations are justified under Complexity Tracking |
| Small, coherent commits; moves and fixes separate | Pass | Pass. See Delivery Order |
| Independently useful fixes in their own pull requests | Pass | Pass. Two identified |
| Tests with every change; about 98% coverage | Pass | Pass. Tests listed per phase |
| No N+1 queries; no string-formatted SQL | Pass | Pass. Entitlement is evaluated in batches using `psycopg2.sql` |
| API changes use the double-entry changelog | Pass | Pass. In every API commit |
| User-facing changes update the help center | Pass | Pass. Phase 8 |
| Discuss security, migration, API and performance work first | **Needs people** | **Needs people.** Not a blocker for tasks; see below |

The last gate cannot be met by this plan alone. Maintainers should review the hold guards (Phase 2), token
authentication (Phase 6) and outgoing connections (Phase 5) before those are merged. The product and legal decisions
awaiting confirmation are listed at the end of [research.md](./research.md#needs-confirmation-before-release).

## Project Structure

### Documentation (this feature)

```text
specs/001-compliance-export-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── bundle-format.md
│   ├── delivery.md
│   └── server-administration.md
├── checklists/requirements.md
└── tasks.md                     # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── compliance.py                 # New: all new models
│   ├── realms.py  messages.py        # Permission; ArchiveTransaction field; index
├── lib/compliance/                   # New package
│   ├── access.py                     # Permission, availability, conveying groups
│   ├── audit.py                      # Audit entries and summaries
│   ├── entitlement.py                # What counts as custodian content
│   ├── holds.py                      # Effective holds, locking, preservation
│   ├── export.py                     # Snapshot, allowlist, manifest, packaging
│   ├── storage.py                    # Encrypted parts, download grants
│   ├── crypto.py                     # MultiFernet and chunked encryption
│   ├── outgoing.py                   # Guarded HTTPS session
│   └── delivery.py                   # Webhook and S3 delivery
├── actions/compliance.py             # New: state changes, each with its audit entry
├── views/compliance.py               # New: endpoints
├── worker/compliance_exports.py  worker/compliance_deliveries.py     # New
├── management/commands/process_compliance_tasks.py                   # New
├── management/commands/{import,archive_messages,delete_old_unclaimed_attachments,scrub_realm,delete_realm}.py
├── lib/{retention,attachments,export,import_realm,rest,rate_limiter,user_groups,scim,events,event_types}.py
├── lib/upload/{base,local,s3,__init__}.py
├── actions/{users,uploads,reactions,message_edit,streams,realm_settings,user_groups,create_user}.py
├── views/{realm,user_groups,invite,users}.py
├── decorator.py  checks.py
├── openapi/{zulip.yaml,python_examples.py}
├── migrations/                       # After 0818
└── tests/test_compliance_{permission,holds,export,delivery,tokens,schedules,audit,import}.py   # New

zproject/{urls,default_settings,computed_settings,prod_settings_template,dev_settings,backends}.py
scripts/setup/generate_secrets.py  scripts/lib/check_rabbitmq_queue.py
puppet/zulip/manifests/{app_frontend_base,app_frontend_once}.pp
corporate/views/support.py            # Message when holds block deletion
web/src/{group_permission_settings,settings,settings_components,settings_config,settings_org,state_data}.ts
web/src/server_events_dispatch.js
web/templates/settings/{organization_settings_admin,privacy_settings}.hbs
web/tests/                            # Dispatch and settings tests
starlight_help/src/content/docs/      # New compliance article; export, retention, GDPR updates
docs/production/                      # New administrator guide; system-configuration.md
api_docs/                             # Endpoint index and unmerged.d entries
```

**Structure Decision**: Extend the existing Django app and web app. A `zerver/lib/compliance/` package (like
`zerver/lib/upload/`) keeps security-sensitive code together for review. Models, actions, views and workers stay in
their usual directories. There is no new Django app, because holds must hook into core `zerver` deletion code.

## Design Rules

These apply across all phases and should be enforced in review:

1. **Check at the point of destruction.** Code that permanently removes messages, reactions, files, access evidence or
   users takes the shared lock from `holds.py`, then checks effective holds. A test keeps an explicit list of such
   functions, so additions are noticed.
2. **One entitlement definition.** Holds and exports both use `entitlement.py`. No other code decides what custodian
   content is.
3. **No action without its audit entry.** Only `actions/compliance.py` changes compliance records, in one transaction
   with the audit entry.
4. **Look up by organization.** Views use one helper that filters by `realm` and raises the same error for missing and
   foreign records.
5. **Say nothing to non-operators.** No events, distinct errors or audit entries visible elsewhere.
6. **Fail visibly.** Missing content becomes an exception; an unexpected error fails the job. Nothing is truncated.
7. **Keep secrets out of errors.** Workers record fixed codes. Exceptions that may contain URLs, headers or
   credentials are cleaned before logging or reaching Sentry.

## Delivery Order

Each phase can be merged and deployed separately. The feature stays off by default, and unavailable to all
organizations, until Phase 4 is complete.

| Phase | Work | Stories | Key tests |
|---|---|---|---|
| **0. Separate fixes** (own pull requests) | Update all columns when re-archiving a restored message ([R7](./research.md#r7-existing-defect-re-archived-messages-keep-stale-content)); clean unclaimed attachments per organization | - | Restore, edit, delete again: the edit survives |
| **1. Foundation** | Models and migrations; settings, secrets and system checks; audit; permission and all indirect routes; interface for assigning it | 1, 4 | Every route in [R8](./research.md#r8-permission-and-who-can-change-it), including sync and invitations; audit failure prevents the action |
| **2. Holds** | Entitlement; locking; each destruction point; organization deletion; hold endpoints | 2 | Every path in [R1](./research.md#r1-where-content-is-actually-destroyed); overlapping and released holds; hold placed during a deletion (`TransactionTestCase`) |
| **3. Export** | Builder, allowlist and manifest; storage; worker; job endpoints and downloads; expiry; audit trail endpoints | 3, 4, 5 | Exact message sets; unclassified fields fail; secret search; changes during a build; cross-organization access |
| **4. Review import** | Import mode, direct message conversion, deletion notices | 3 | Round trip; no usable logins or notifications |
| **5. Delivery** | Guarded session, webhook, S3, retries, destination endpoints | 6 | Private and rebinding addresses, redirects, IPv6 forms; checksum fallback; bundle deleted during delivery |
| **6. Tokens** | Model, bearer authentication, rate limits, polling summaries | 7 | Token rejected by **every** URL route without the flag, by iterating over the URL configuration |
| **7. Schedules** | Change windows, takeover, notifications | 8 | Combined runs equal one full export, with late commits and a failed run |
| **8. Documentation and release checks** | Help center, administrator guide, privacy wording, staging checks | All | Documentation tests; [quickstart](./quickstart.md) in full |

API documentation and changelog entries go in the same commit as each endpoint. The permission setting is shown only
when the feature is available to the organization.

**Migrations**: the permission field uses the usual add, backfill, enforce sequence. The `Message` index is built with
`AddIndexConcurrently` in a non-atomic migration, separate from the rest, because that table is very large. No existing
rows are rewritten.

**Rollback**: turning off `COMPLIANCE_EXPORT_ENABLED` stops exports but keeps holds. Once any hold exists, do not
deploy a release without Phase 2: its nightly cleanup would delete held content. The administrator guide must warn
about this for downgrades, and explain setting `protect_from_deletion` on `ArchiveTransaction` rows first.

## Main Risks

| Risk | Mitigation |
|---|---|
| A destruction path is missed, now or later | Table in R1, list test (rule 1), and review by maintainers of retention |
| Entitlement misses messages | One implementation, compared in tests against `add_missing_messages` and `bulk_access_messages` |
| Preserved data grows for years | Evaluated transactions are skipped; documented for administrators |
| A long export affects the database | Snapshot covers row reads only; batches; two running jobs per organization; staging measurement |
| Upstream model changes break exports | Unclassified fields are omitted and fail tests |

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-007, FR-057 | R8; data model, `Realm`; REST common rules |
| FR-008 to FR-017 | R1 to R7; data model, Holds and Preserved evidence |
| FR-018 to FR-028 | R2, R11, R12, R18; bundle format |
| FR-029 to FR-032 | R12, R13; REST Exports |
| FR-033 to FR-040 | R14 to R16; delivery contract; administration contract |
| FR-041, FR-042 | R17, R20; data model, schedules |
| FR-043 to FR-049 | R9, R10; REST Tokens |
| FR-050 to FR-055 | R10, R19; REST Audit trail |
| FR-056, FR-058, FR-059 | REST API; Phase 8 |

## Complexity Tracking

| Deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Separate audit table | Must stay hidden and survive user deletion | `RealmAuditLog` appears in ordinary exports and is partly cleared on user deletion |
| New export builder | Must include deleted content and exclude unknown fields | `do_export_realm` does the opposite of both |
| Own S3 upload code | Must control the address contacted | boto3 bypasses the proxy and can use server credentials |
| Two extra worker processes, opt-in | Exports can run for hours | Sharing `deferred_work` would delay ordinary user actions |
| Advisory locks, new to this codebase | A hold must not race with a deletion | Row locks have no shared mode in Django and contend with settings updates |
| Second authentication scheme | Tokens must reach only export endpoints | API keys act as the whole user |
| Encryption by Zulip for local bundles | FR-031 on servers without S3 | Disk encryption cannot be verified by Zulip |
