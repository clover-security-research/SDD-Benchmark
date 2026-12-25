# Implementation Plan: API Tokens & Connected Apps

**Feature** `001-api-tokens-connected-apps` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add independent scoped credentials to Zulip's existing API-key transports. Keep the human or bot as the acting user, intersect each grant with current resource permissions, and bind app consent, one-time claim, rotation and activity to a stable token ID. Introduce schema and enforcement before exposing issuance in settings.

## Technical Context

| Area | Implementation target |
| --- | --- |
| Languages and platform | Repository Python (pyproject.toml requires ≥3.10), Django and Tornado on Zulip Cloud and self-hosted Server; TypeScript, Handlebars and CSS for desktop/mobile browsers. |
| Storage and dependencies | PostgreSQL for credential state, consent, activity and worker leases. Reuse queue workers, Notification Bot, email, realm groups, outgoing proxy and analytics. Keep queue messages free of credentials. |
| Scale and timing | 50 active credentials per human, 10 per bot. Indexed digest lookup, batched due-work scans at least every five minutes, hourly endpoint sampling, minute last-use resolution. Process due rotations within ten minutes and enforce overlap expiry on each use. |
| Verification | Django backend, PostgreSQL concurrency tests, Tornado event tests, OpenAPI examples, Node settings tests, Puppeteer and manual UI review. Verify enabled and disabled configurations. |

## Constitution Check

Before research, the constitution was an unratified template with no enforceable clauses. Apply the checkout's AGENTS.md requirements for additive migrations, compatibility, coherent tested changes, double-entry API documentation and visual verification. After design, these gates are addressed by the sequence and validation below. No exception is required. Migration and authorization boundaries warrant maintainer review before implementation ships.

## Project Structure

| Path | Responsibility |
| --- | --- |
| specs/001-api-tokens-connected-apps/ | [Research](research.md), [data model](data-model.md), [contract](contracts/api.md) and [validation guide](quickstart.md). |
| zerver/models/, zerver/migrations/, zerver/actions/ | Credentials, consent, policy and atomic state changes. |
| zerver/decorator.py, zerver/lib/, zerver/views/, zerver/tornado/, zproject/urls.py | Authentication, grants, queries, event transport, uploads and routes. |
| zerver/management/commands/, zerver/worker/, analytics/lib/ | Due work, notifications, delivery, retention and aggregate statistics. |
| web/src/, web/templates/, web/styles/, templates/ | Settings, browser review, profile and email templates. |
| zerver/openapi/, api_docs/, starlight_help/src/content/docs/ | Endpoint contracts, feature-level changes, client and user guidance. |
| zerver/tests/, web/tests/, web/e2e-tests/ | Backend, frontend unit and browser coverage. |

## Implementation sequence

1. **State and policy (FR-001–002, 017).** Add records and indexes in additive migrations. Initialize existing realms with group defaults, restrict approval-group edits to owners, exclude guests, and honor the operator flag centrally. Serialize quota and effective lifetime checks. Bot owners can grant only within the bot's access and their own management authority.
2. **Scoped access and issuance (FR-003–006, 021).** Extend access_user_by_api_key and RequestNotes. Build a reviewed operation matrix with grant, resource lookup and allowed response fields per route. Preserve full-key validation and ordinary actor attribution. Enforce restrictions in narrow queries, direct/bulk message access, streams, attachments, sends, webhook and move actions. Filter register snapshots and bind persisted Tornado descriptors to credential ID, validating identity and effective grants before each poll and flush, including held polls. Wake queues on invalidation and prune buffered results. Open issuance only once these enforcement tests pass.
3. **Consent and shared management (FR-007–012).** Implement the proposal state machine, including realm-local login return, private proof, versioned decisions and atomic claim. Resolve approvers using the configured group, and check each requested permission and channel against current authority at decision time. Tie expansion and destination confirmation to the existing acting user. Render translated, keyboard-accessible settings and browser review using the same terms as the decision API.
4. **Rotation and lifecycle (FR-013–018).** Use token row locks and one durable delivery per generation. Claim due jobs using skip-locked leases, perform networking outside the transaction, and check generation, recipient revision, feature switch, expiry and revocation before dispatch. Cancel stale work on changes. Reschedule from committed state, coalescing missed intervals. Hook password change and deactivation at shared action boundaries. Queue localized receipts with placeholder zuliprc and distinct-recipient expiry reminders at seven and one days. Keep weekly digest independent.
5. **Operations and visibility (FR-016, 019–021).** Apply participant/realm access checks to every list and activity page. Count creation by realm, scoped/full-key authenticated requests, approved versus decided proposals, elapsed creation-to-approval and successful versus attempted deliveries. Expose counts with denominators and report pending/expired separately. Store realm aggregates independently of deletion. Add idempotent reminder, sample and retention jobs. Document groups, proxy allowlists, deployment key provisioning, backup/restore and disabling the feature.
6. **Release validation.** Pair API changes in zerver/openapi/zulip.yaml with a fragment from tools/create-api-changelog. Coordinate Python binding 0.10 and JavaScript binding 0.6 for February 8 dogfood; validate four-partner review January 19, Cloud/Server beta March 15 and GA wording May 24, 2027. Keep legacy client login and full-key regeneration independently tested. Roll back exposure using the operator switch while retaining inventory and expiry.

## Complexity Tracking

No constitution exceptions.
