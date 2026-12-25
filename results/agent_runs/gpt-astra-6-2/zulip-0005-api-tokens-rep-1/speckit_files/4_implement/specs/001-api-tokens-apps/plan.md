# Implementation Plan: API tokens & connected apps

**Feature** `001-api-tokens-apps` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Let a human or bot delegate specific Zulip operations and channels to a tool, then revoke that tool independently. A realm-local app proposal uses the same grant model, with versioned browser consent and private one-time pickup. A scoped request continues to act as the authorizing user throughout Django and Tornado. The grant further limits every operation and every returned resource.

## Technical context

| Area | Design |
| --- | --- |
| Runtime | Existing Python ≥3.10 project, locked Django 5.2, Tornado, TypeScript 6, Handlebars and Zulip web settings |
| Storage and jobs | PostgreSQL grants, indexed lookups, request transitions and due jobs. RabbitMQ workers for notifications and bounded outbound HTTPS |
| Platforms | Zulip Cloud and self-hosted servers, desktop and mobile browser handoff, API clients and incoming webhooks |
| Scale | 50 active grants per human, 10 per bot. Index credentials and due times. Batch event authorization by grant and channel, avoid a write on every call |
| Timing | Sweep every five minutes, maximum 24-hour overlap, last use rounded to a minute, hourly endpoint samples retained 90 days |
| Verification | Django tests with real transactions, Tornado event queue tests, OpenAPI tests, Node tests and browser verification in a provisioned development realm |

## Constitution check

**Before research.** The constitution file contains an unratified template with no operative principles. The applicable repository gates are existing architecture, online-safe migrations, API compatibility and double-entry documentation, tests alongside each change, and manual verification of user-facing changes. The design can satisfy each gate within this checkout, with binding releases tracked separately.

**After design.** Additive schema and deployment sequencing preserve existing keys. The contracts specify default-deny authorization and current-permission checks. The validation guide exercises queue delivery, competing decisions and revocation, and identifies external release evidence. No design exception is required. Security, migration and partner reviews are implementation and release gates.

## Project structure

| Location | Responsibility |
| --- | --- |
| `zerver/models/`, `zerver/migrations/` | Realm group and lifetime settings, grants, credentials, requests, delivery and activity tables |
| `zerver/actions/`, `zerver/lib/`, `zerver/decorator.py` | Transactional lifecycle actions, verified grant context, entity filters, safe deliveries and notifications |
| `zproject/urls.py`, `zerver/views/`, `zerver/tornado/` | Management and consent routes, Basic/webhook dispatch, file access, queue registration and delivery |
| `zerver/management/commands/`, `zerver/worker/`, `puppet/zulip/` | Periodic scan, retry workers, reminders, retention and production scheduling |
| `analytics/` | Realm/time aggregates for adoption, approval and rotation |
| `web/src/`, `web/templates/settings/`, `web/styles/` | Personal and organization settings, accessible consent and Activity, bot ownership and admin profile links |
| `zerver/openapi/zulip.yaml`, `api_docs/`, `starlight_help/src/content/docs/` | Machine-readable contract, matching unmerged changelog, setup, handoff and lifecycle help |
| `zerver/tests/`, `web/tests/` | Focused backend, concurrency, compatibility and web tests |

## Implementation sequence

1. **Foundation (FR-001–004).** Add schema with safe defaults for existing realms and no migration of user keys. Resolve group defaults for existing and newly created realms. Provision encryption keys on all web/worker hosts before enabling issuance. Introduce the default-on operator setting. Centralize grantability, caps, bot ownership and account locking.
2. **Enforcement (FR-005–007, FR-018).** Implement authentication and operation classification before exposing issuance. Reuse the existing user permission checks at each data boundary. Cover message filters, attachments, webhook sends, queue polling and initial state. Require future API additions to explicitly declare scoped behavior. Build direct issuance, one-time zuliprc, introspection and revocation against this enforcement layer.
3. **Consent (FR-008–011).** Ship realm-bound proposal, login return, review, escalation, decision and app claim together. Use versioned grant snapshots and display the acting user and destination on both review screens. Escalation must never change the requester's own permissions.
4. **Operations (FR-012–017).** Install workers and scheduler before enabling rotation configuration. Persist generation and retry deadlines, cancel stale deliveries and schedule reminders. Apply deactivation and password revocation in the same transaction as the account change. Use separate admin inventory queries for active lists and retained profile history. Count creations per realm, authenticated scoped/full requests, approved/decided proposals with elapsed creation-to-approval time, and successful/terminal rotation deliveries per generation. Exclude samples, test deliveries and intermediate retries from rotation outcome counts.
5. **Interfaces and rollout (FR-002, FR-009, FR-013–018).** Build settings, request and profile surfaces with existing components, translatable permission labels, keyboard focus and one-time-secret affordances. Pair each API increment with OpenAPI examples, feature-level notes and tests. Verify mobile handoff and binding discovery. At GA rename the legacy setting “Full access key” and recommend scoped grants in integration setup help.

## Design artifacts and release evidence

- [Research decisions](research.md) record integration points and alternatives.
- [Data model](data-model.md) defines durable invariants and state transitions.
- [Authorization](contracts/authorization.md) and [integration interfaces](contracts/integrations.md) define the service boundaries.
- [Quickstart](quickstart.md) maps acceptance evidence to the specification.

Target partner review on January 19, 2027 (SC-005). Gate February 8 dogfood on Python 0.10 and JavaScript 0.6 discovery and event selection using existing bot code. Target Cloud and Server 12.0-beta1 on March 15 after SC-001–004 pass, and GA on May 24. If rollout must stop, disable scoped authentication, consent, claims and delivery with the operator switch, drain workers and preserve legacy traffic. Re-evaluate expiry and job state before resuming.

## Release evidence

[Local implementation verification](quickstart.md#implementation-verification-december-25-2026) records the exercised server, database and browser paths. Independent security and online-migration reviewers have not signed off.

| 2027 gate | Evidence still required |
| --- | --- |
| January 19 partner review | Representatives of the four use cases describe the effective user, accessible channels, operations and expiry. Record misunderstandings and resulting changes. |
| February 8 dogfood | Run the released Python 0.10 and JavaScript 0.6 bindings with existing bots and verify discovery and live selection. |
| March 15 beta | Record deployment results for SC-001 through SC-004, including a running integration switching credentials during rotation. |
| May 24 GA | Confirm the final full access key wording and scoped-token setup guidance in the release. |
