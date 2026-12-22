# Implementation Plan: Message Review

**Feature branch identifier** — `001-message-review` (detached HEAD)  
**Date** — 2026-12-09  
**Spec** — [Message Review](spec.md)

## Summary

Hold channel posts subject to review in a separate private store after ordinary send validation. Provide a sender-only feed entry and a reviewer queue for claims, hand-offs and decisions. Approval runs the ordinary send pipeline once using the current reviewed revision and original sender and time. Add scoped email confirmation and optional asynchronous classification on top of the same resolution state machine.

## Technical Context

| Area | Design |
| --- | --- |
| Language and dependencies | Python 3.10+ per `pyproject.toml`, Django ORM/views, PostgreSQL, Tornado events, RabbitMQ workers, TypeScript, Handlebars and CSS. Existing upload backends, email/push and outgoing HTTP transport. |
| Storage | PostgreSQL for settings, private item/revision, history, capabilities and durable work. Existing attachment storage for bytes. |
| Platform and scope | Zulip Server on Linux, bundled web app and feature-negotiated server contract for supported mobile clients. Native mobile UI is a companion client dependency. Channel sends only. |
| Bounds | Default 20 pending per sender per realm, up to 50 unique items per bulk request, 30-minute claim window, 14-day pending lifetime and 30-day restricted rejection retention. Indexed keyset queue and batched due work. Classifier wall time ≤10 seconds per attempt and one eligible retry after 30 seconds. |
| Verification | Django backend integration and PostgreSQL concurrency tests, event schema and register-state tests, Node UI tests and visual/manual workflows. [Quickstart](quickstart.md). |

## Constitution Check

The constitution is the unfilled Spec Kit template. No ratified principles or exception gates are defined. The repository's contribution rules supply the design checks.

| Check | Before research | After design |
| --- | --- | --- |
| Fit Zulip's architecture | Reuse sends, groups, events and jobs. | Anchored to existing entry points in [research](research.md). |
| Protect content and make state transitions atomic | Keep holds outside public message storage and recheck authority at use. | Defined access and transaction rules for API, files, email and classifier. |
| Preserve compatibility and deploy safely | Use additive schema, default Off and capability negotiation. | Defined legacy send behavior, an additive migration and independent activation controls. |
| Verify and document changes | Include backend, web and client-facing validation. | Quickstart covers regressions, concurrency and rollout. Implementation will include API, help and upgrade documentation. |

## Project Structure

```text
specs/001-message-review/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── api.md
│   └── classifier.md
└── quickstart.md

zerver/
├── models/ and migrations/    # review settings, restricted state and work
├── actions/ and lib/          # holds, policy, authorization and decisions
├── views/ and urls.py         # API and confirmation routes
├── worker/ and management/   # classifier, notifications and due work
├── openapi/ and tests/        # schemas, event and integration tests
└── tornado/                   # capability-filtered review invalidations
templates/zerver/              # signed-out confirmation pages and emails
web/
├── src/                       # settings, local echo, feed overlay and queue
├── templates/ and styles/     # review surfaces
└── tests/
analytics/                     # content-free rollout measures
api_docs/                      # API and feature level documentation
starlight_help/src/content/docs/
```

## Implementation Design

1. **Settings and hold (FR-001–006).** Add additive realm/channel settings and store held sends separately. Integrate at the validated user send boundary, including scheduled sends at dispatch and user-authorized gateway/integration sends. Use actual bot attribution for delivery and the bot owner's policy identity. Add isolated attachment access before enabling holds.
2. **Queue and delivery (FR-007–012, FR-018–019).** Add scoped query, claim, hand-off, resolve, history and bulk actions. Resolve using shared locked transitions and ordinary delivery. Build reconnect and revocation, sender overlay/edit/restore, settings and reviewer queue. Schedule bounded expiry, claim lapse and retention cleanup. Integrate membership and account changes to invalidate access and claims, including inherited group changes.
3. **Notifications and email actions (FR-013–014).** Use durable per-recipient work and claim/eligibility checks at send and action time. Connect channel work counts to push and digest, sender presence to reminders and resolution to sender-only feedback. Use separate audience-bound confirmation grants.
4. **Classifier (FR-015–017).** Add policy-controlled destinations and validation first. Dispatch durable revision jobs off the send path. Share validators and transport with Test. Feed matching outcomes through the same resolution machinery. Human review remains usable throughout.
5. **Release and reporting (FR-018–020, SC-001–005).** Write content-free audit changes and daily measures, publish API changes using the double-entry changelog, and document the feature under channel permissions, organization settings and notifications. Verify supported mobile queue and signed-out flows before enabling cohorts. Use deployment-controlled realm eligibility and a separate default flip. Keep resolution, recovery and cleanup available after intake rollback. Suggest New members for #general through existing administrator onboarding on new open-sign-up realms.

### Rollout decisions

Treat 2027-02-01 (Cloud partners), 2027-03-08 (default availability and spec's 12.0-beta1 milestone), and 2027-05-17 (GA target) as product milestones. The checkout already heads its API changelog with 14.0. Document the actual target branch's release and feature level using Zulip's release tooling. A 12.0 server milestone would require a separate coordinated release branch/backport. Self-hosted installs on the release carrying the feature need no extra setup for human review.

Measure hold-to-approval median within partner-supplied working hours and later moderator deletions for the approved cohort. Use a provisional 30-day deletion observation window and report only mature cohorts for the <1% criterion. Record the daily hold count, resolution latency, approve/reject ratio and classifier/email resolution shares from state transitions, including system expiry as its own source so it can be excluded from human/classifier decision ratios.
