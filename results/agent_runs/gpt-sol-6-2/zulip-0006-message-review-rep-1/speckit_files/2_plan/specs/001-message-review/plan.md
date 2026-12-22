# Implementation Plan — Message Review

**Branch** `001-message-review` | **Date** 2026-12-09 | **Spec** [Message Review](spec.md)

## Summary

Add private, channel-scoped review between ordinary send validation and delivery. Store held submissions and revisions separately, enforce live reviewer eligibility, and publish approved content through the existing Zulip message pipeline. Expose a shared queue through the web app and versioned server APIs for the external mobile client. Treat email and classifier decisions as inputs to the same transaction that resolves human decisions.

## Technical Context

- **Language and runtime** — Python (project minimum 3.10), Django, TypeScript/JavaScript, Handlebars and CSS.
- **Infrastructure** — PostgreSQL, Zulip's Tornado event queues, RabbitMQ workers, existing upload storage, scheduled maintenance commands, email and mobile push infrastructure.
- **Platform** — Hosted and self-hosted Linux server, web browsers and API-compatible mobile clients.
- **Validation** — Targeted Django tests, Node and Puppeteer tests, mobile and signed-out acceptance tests, and Zulip lint/type checks.
- **Constraints** — Default cap of 20 pending per sender per organization, 50 per batch, 30-minute inactivity lease, 14-day pending lifetime, 30-day rejected/expired content retention, 10-second classifier timeout and one eligible retry after 30 seconds. Avoid network I/O under database locks.
- **Scale** — Bound queue/history reads with pagination and indexed predicates. Run expiration, notification and analytics jobs in batches. Use recipient-targeted invalidations and reuse ordinary delivery fan-out after approval. Measure the design-partner targets in the specification.

## Constitution Check

The constitution file contains the stock placeholders. Before research, use the applicable repository contribution rules as gates. The design must reuse existing subsystems, maintain compatibility and privacy, and have a focused verification plan.

Post-design review passes these planning gates. The plan uses existing service boundaries, additive migrations and ordinary delivery. It identifies authorization, compatibility, migration, API documentation and verification work. Release depends on executing those checks and coordinating the documented mobile API with a supporting client.

## Project Structure

| Area | Repository paths |
|---|---|
| Data and state changes | `zerver/models/`, `zerver/migrations/`, `zerver/actions/message_send.py`, proposed review actions and access helpers in `zerver/actions/` and `zerver/lib/` |
| HTTP and events | `zerver/views/`, `zproject/urls.py`, `zerver/lib/events.py`, `zerver/openapi/zulip.yaml` |
| Background work | `zerver/worker/`, `zerver/management/commands/`, `templates/zerver/emails/`, `analytics/` |
| Web | `web/src/`, `web/templates/`, `web/styles/` |
| Verification and docs | `zerver/tests/`, `web/tests/`, `web/e2e-tests/`, `api_docs/unmerged.d/`, `starlight_help/src/content/docs/` |

## Implementation design

1. **Configuration and intake (FR-001–006, FR-019–020).** Add additive migrations with review off by default. Use the channel permission settings UI and serializers, realm review defaults and a shared rollout predicate. Apply eligible policy after normal validation. Reuse membership and waiting-period rules, evaluating exemptions and role/age against the bot owner where applicable. Serialize count-and-create by sender in the organization. Keep the actual bot as sender and cap owner of its own pending submissions. Inventory channel send entry points, including scheduled sends, incoming integrations and email gateway. Apply the same routing to user-originated channel posts, including scheduled sends at dispatch, and explicitly identify system-generated notices that bypass it. Use explicit intake outcomes so internal callers never mistake held IDs for message IDs.
2. **Lifecycle and privacy (FR-005–012).** Put authorization, version and state checks inside the locked transition. Preserve original send time, validate the current content and destination again on approval, and run ordinary delivery and the outcome write atomically. Manage held attachment references and access separately through upload/download boundaries. Recheck delegation on every read and mutation and reconcile claims after permission changes. Use independent transactions for bulk items. Add idempotent expiry and retention processing.
3. **Client integration (FR-005–009, FR-011–012, FR-015).** Implement private initial state and live invalidations, with authenticated refetch. Overlay sender entries at their original time in relevant feeds and keep them out of normal read/unread state. Reconcile local echo and remove the held entry as the normal delivered message arrives. Add sender controls, queue, badge, history, batch actions, delegation and notification settings. Reuse the web channel settings and scheduled-message patterns. Coordinate mobile support through the same server contract.
4. **Notifications, email and classifier (FR-013–017).** Use existing queues and scheduling. Revalidate eligibility at notification send and link redemption. Separate scoped signed-out confirmation from authenticated views. Use deployment-approved classifier destinations, structured responses and version-bound jobs. Recheck configuration and revision before applying results. See [external services](contracts/services.md).
5. **Audit, measurements and rollout (FR-018–019, SC-001–005).** Use existing audit and analytics infrastructure with content-free metrics. Record hold-to-resolution times, source/outcome and delivered ID so the design-partner working-hours cohort and subsequent moderator deletions can be measured. Evaluate mobile first-attempt approval through design-partner acceptance sessions. Use release/deployment controls for Cloud design partners on 2027-02-01 and Cloud beta on 2027-03-08, and ship self-hosted support from Server 12.0-beta1. Target GA on 2027-05-17. Show the open-signup #general suggestion through admin onboarding. A rollout shutdown stops creation of new holds while preserving authorized resolution and cleanup of existing items.

## Design artifacts

[Research](research.md) · [Data model](data-model.md) · [Client contract](contracts/client.md) · [External services](contracts/services.md) · [Validation guide](quickstart.md)
