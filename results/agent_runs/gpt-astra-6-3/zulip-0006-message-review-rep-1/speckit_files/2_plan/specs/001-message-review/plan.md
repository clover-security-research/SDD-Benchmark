# Implementation Plan: Message review

**Branch** `001-message-review` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-24 · **Input** [spec.md](spec.md)

## Summary

Hold selected validated channel submissions in private PostgreSQL records. Publish once through Zulip's existing delivery path after a current, authorized approval. Share one state machine across web, mobile API, email, automation and expiry. Keep ordinary sends on the existing path by default.

## Technical Context

- **Language/version** Python ≥3.10, Django 5.2.18 (uv.lock), TypeScript 6 and existing JavaScript.
- **Primary dependencies** Django ORM, Zulip Markdown, Tornado event queues, RabbitMQ workers, Handlebars and existing email, push and presence services.
- **Storage** PostgreSQL and existing local or S3 upload backends. No new service required.
- **Testing** Django backend and transaction tests, OpenAPI and event schema checks, Node tests, Puppeteer and multi-session manual checks.
- **Target/platform** Linux Cloud and self-hosted web service, responsive web and phone email pages. Native mobile consumers use the public contract and require coordinated client releases outside this checkout.
- **Performance goals** No classifier or mail I/O in send transactions. Indexed queue pagination and grouped counts, bounded background scans, ten-second classifier deadline. Measure partner median approval under ten minutes separately from server latency.
- **Constraints and scope** FR-01–28. Default 20 pending per sender, 50 decisions per request, 14-day expiry and 30-day rejected retention. Exclude DMs, Report message and changes to published message semantics.

## Constitution Check

**Before research — pass.** The constitution contains template placeholders only. No ratified gates apply. Use AGENTS.md for maintainability, testing, documentation and review. Flag migrations, permission boundaries and API compatibility for maintainer review before deployment.

**After design — pass.** The design uses existing services, additive schema, explicit compatibility negotiation, scoped authorization and documented verification. No constitutional exceptions. [Research](research.md) records choices including preview-safe email confirmation.

## Project Structure

### Documentation (this feature)

Under `specs/001-message-review/`, [research.md](research.md) records Phase 0. Phase 1 comprises [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md). Task generation is separate.

### Source code (repository root)

| Area | Existing locations and planned work |
| --- | --- |
| Persistence | `zerver/models/`, `zerver/migrations/` for review entities, Realm and Stream fields, group dependencies and audit types |
| Authorization and actions | New message_review modules in `zerver/lib/`, `zerver/actions/`, `zerver/views/`, routes in `zproject/urls.py`, integration in `zerver/actions/message_send.py`, `zerver/actions/uploads.py`, `zerver/lib/attachments.py`, `zerver/views/upload.py` |
| Sync and jobs | `zerver/lib/events.py`, `zerver/lib/event_schema.py`, `zerver/worker/`, `zerver/management/commands/`, `templates/zerver/`, `analytics/lib/counts.py` |
| Clients | `web/src/compose.ts`, `web/src/stream_edit.ts`, `web/src/server_events_dispatch.js`, `web/src/left_sidebar_navigation_area.ts`, new queue/store modules, `web/templates/`, `web/styles/` |
| Verification and docs | `zerver/tests/`, `web/tests/`, `web/e2e-tests/`, `zerver/openapi/zulip.yaml`, `api_docs/`, `starlight_help/src/content/docs/` |

### Integration order and regression controls

1. Introduce nullable references and Off defaults following `docs/subsystems/schema-migrations.md`. Register group settings, deletion checks and audit events. Keep enablement gated until private reads, file controls and decision paths ship. Test age boundaries, bots, nested membership and unchanged posting denials.
2. Implement the [transaction model](data-model.md) and shared submission path. Reuse safe rendering without external previews or ordinary fan-out. Test rollback, scheduled sends, races, file cleanup and later standard message operations. Verify backdated publication uses a fresh message ID for sync and unread handling.
3. Expose the [interfaces](contracts/interfaces.md) with registration, replay and revocation tests. Follow `docs/documentation/api.md`, run `tools/create-api-changelog` and pair its unmerged ZF identifier with OpenAPI Changes notes. Update send, register and events documentation and examples together.
4. Build translated settings, sender overlay, queue, history, bulk selection and notification controls. Reconcile local echo before normal ID handling, including compose notification links. Reuse ordinary editing controls with hold-specific saves. Test keyboard navigation, RTL, themes, narrow screens and reconnects. Follow `docs/documentation/helpcenter.md` for channel permissions, posting and reviewer guidance.
5. Integrate durable notification, classification and deadline jobs with deployment scheduling. Test duplicate jobs and stale responses. Ship audit reporting and verify [acceptance scenarios](quickstart.md) before enabling.

### Rollout and measurement

Restrict Cloud enablement to design partners from 2027-02-01. Target general Cloud and Server 12.0-beta1 availability 2027-03-08 and GA 2027-05-17. Suggest new-member review in #general only to new open-signup organization admins. Never change Off automatically. If rollout pauses, freeze new enablement, preserve existing enforcement and keep queues and deadlines available. Drain holds before removing compatible workers or schema.

Aggregate daily UTC holds by creation and outcomes by resolution, median elapsed resolution time, approval/rejection counts and ratio (undefined for zero denominator), classifier and email shares of decisions. Count expiry as rejection and track withdrawal separately. Use metadata only. For the 30 days before GA measure each partner's local working-hours submissions approved by cutoff using elapsed time, report outstanding totals alongside medians, and join approved message IDs to moderator deletions observed by cutoff across partners. Require SC-01–05 including partner sign-off.
