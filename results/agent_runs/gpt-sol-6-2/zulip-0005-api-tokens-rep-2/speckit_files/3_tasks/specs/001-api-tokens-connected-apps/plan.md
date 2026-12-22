# Implementation Plan · API Tokens & Connected Apps

**Feature** `001-api-tokens-connected-apps` | **Checkout** Detached HEAD | **Date** 2026-12-09 | **Specification** [spec.md](spec.md)

## Summary

Add realm-bound scoped API tokens for users, bots and connected apps. Authenticated calls continue to act as their existing Zulip account, with an additional grant enforced at operation, resource and live event boundaries. Use web settings and versioned app consent to manage issuance, PostgreSQL transactions for credential lifecycle, and scheduled jobs for signed rotation delivery and retention.

## Technical Context

| Context | Design |
| --- | --- |
| Languages | Python 3.10+, TypeScript, Handlebars and CSS |
| Dependencies | Django 5.2, Tornado, existing PostgreSQL, RabbitMQ and egress proxy, Zulip web toolchain |
| Storage | Additive Django migrations, indexed PostgreSQL grant/secret version/request/activity/job records, existing cache and queue infrastructure |
| Testing | Zulip targeted Django and transaction suites, Tornado/event tests, Node tests, browser validation and OpenAPI documentation checks |
| Target platform | Zulip Cloud and self-hosted Linux server, desktop/web settings and existing API clients |
| Project type | Zulip server and web application with separately released Python and JavaScript bindings |
| Performance goals | Indexed credential lookup, channel filters before pagination, at most one usage sample per token/endpoint/hour and one last-used update per minute. Dispatch due rotations within 10 minutes. |
| Constraints | Legacy auth compatibility, per-owner quotas, 24-hour proposal deadline and rotation overlap, 10-second delivery timeout, five retries over two hours, 90-day usage retention and 30-day offboarding visibility |
| Scope | Nine scopes, four user stories, existing REST/webhook/event surfaces, personal/bot/admin settings, approval, rotation, notifications, analytics and supported binding rollout |

## Constitution Check

The constitution is an unfilled template. The pre-design gates use `AGENTS.md` and Zulip's existing contribution, API and migration guidance. The design passes the planning gates below. Implementation and release verification remain to be performed.

| Gate | Before design | After Phase 1 |
| --- | --- | --- |
| Reuse project conventions | Existing Django/Tornado and settings architecture | Reuses shared auth, resource checks, settings, group policies, worker, email and Notification Bot patterns |
| Preserve compatibility and deploy safely | Additive change with legacy behavior retained | No legacy backfill. Gate scoped enablement until schema and all serving processes support the new auth and queue checks. |
| Define and document API and settings | Existing Zulip API and help conventions | HTTP, UI and delivery contracts defined. Plan double-entry API changelog, feature-level discovery, help and operator documentation. |
| Verify critical paths and failure modes | Targeted backend, frontend and manual checks | Quickstart covers scope, events, concurrency, rotation, offboarding and compatibility. Review schema and credential design before enablement. |

## Project Structure

```text
specs/001-api-tokens-connected-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── api.md
    ├── rotation.md
    └── ui.md
```

| Repository paths | Integration |
| --- | --- |
| `zerver/models/`, `zerver/migrations/`, `zerver/actions/`, `zerver/views/` | Token lifecycle and policy, request/review/claim and admin/user REST surfaces |
| `zerver/decorator.py`, `zerver/lib/request.py`, `zproject/urls.py` | Shared key auth, scoped request identity and route declarations |
| `zerver/views/message_fetch.py`, `zerver/lib/message.py`, `zerver/lib/streams.py`, `zerver/views/upload.py`, `zerver/views/tusd.py`, `zerver/lib/webhooks/common.py` | Resource-level authorization on reads, writes, attachments and webhook destinations |
| `zerver/views/events_register.py`, `zerver/lib/events.py`, `zerver/tornado/`, `zproject/tornado_urls.py` | Registration state and queue binding, revalidation and filtering |
| `zerver/management/commands/`, `zerver/worker/`, `zerver/lib/outgoing_http.py`, `puppet/zulip/templates/supervisor/`, `zproject/` | Scheduling, delivery, retention and deployment policy |
| `zerver/lib/send_email.py`, `templates/zerver/emails/`, `analytics/lib/counts.py` | Receipts, reminders, creation count, scoped share, approval rate/latency and rotation success |
| `web/src/settings_sections.ts`, `web/src/settings_bots.ts`, `web/src/settings_org.ts`, `web/src/user_profile.ts`, `web/templates/settings/` | Settings, consent, review and offboarding UI |
| `zerver/tests/`, `zerver/transaction_tests/`, `web/tests/` | Regression coverage using existing test runners |
| `zerver/openapi/zulip.yaml`, `api_docs/`, `starlight_help/src/content/docs/`, `docs/production/` | API contract, double-entry changelog, help and operator configuration |

## Design sequence

1. **Scoped credentials and enforcement (FR-001–005, FR-012–013, FR-018).** Land additive model/policy changes and transactional lifecycle, then inventory each authenticated operation, including Basic, webhook, upload/TUS and Tornado. Enforce scoped checks before enabling issuance. Preserve resource confidentiality and existing role checks. Review attachment delivery to avoid granting standalone access that outlives a token or channel grant. Hook password change/reset and account or bot deactivation into token revocation, including the management command. Keep legacy key regeneration independent.
2. **Consent and expansion (FR-006–009).** Reuse realm group checks and existing settings patterns. Implement versioned proposals, review and notification, then atomic claim. Exercise concurrent approval/claim, stale reviews, organization boundaries and expansion with fixed subject. Validate app-proposed rotation destinations under the same operator policy as manager edits.
3. **Rotation, activity and offboarding (FR-010–017).** Use due-work indexes, durable retries and signed delivery, no raw secrets in queue messages. Track lifecycle activity apart from RealmAuditLog and sample usage independently of legacy activity. Dispatch receipts, reminders and Notification Bot notices from committed lifecycle events. Bound cleanup and check secret/export handling. Track credential metrics as aggregate counters and timing distributions.
4. **Documentation and rollout (FR-018, SC-001–006).** Use [the Zulip API changelog rules](../../.claude/rules/api-changelog.md) and publish binding compatibility guidance. Release binding support for metadata discovery and automatic event filtering as a rollout dependency. Use design-partner review on 2027-01-19, dogfood and supported bindings on 2027-02-08, beta on 2027-03-15 and GA on 2027-05-24 as the spec's targets. Run mixed-version deployment checks and use the operator switch for rollback. Collect the first-attempt usability result and run compatibility checks with existing mobile, terminal and webhook clients.

## Phase outputs

Phase 0 decisions and alternatives are in [research.md](research.md). Phase 1 defines the [data model](data-model.md), [HTTP API](contracts/api.md), [rotation webhook](contracts/rotation.md), [web UI](contracts/ui.md), and [validation guide](quickstart.md).
