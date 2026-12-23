# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

## Summary

Add channel-level message review to Zulip. Normal channel-send permission checks remain authoritative; qualifying submissions are stored in a dedicated review store and delivered only through sender- and reviewer-authorized APIs and events. Approval converts the latest held version into a normal channel message through Zulip's existing delivery path, retaining the original send time. The web app gains channel settings, a responsive review queue, sender status controls, and email action pages. Workers handle classifier calls, notifications, expiry, claim timeouts, and retention cleanup. Reviewer mobile pushes use Zulip’s existing push system; native app UI/client changes are outside this checkout and must consume the documented API and push contracts.

## Technical Context

**Language/Version**: Python 3.10+ (Django backend), TypeScript/JavaScript and Handlebars (web client)

**Primary Dependencies**: Django 5.0, PostgreSQL, RabbitMQ queue workers, Zulip's Tornado event system, existing user-group and email systems

**Storage**: PostgreSQL via Django models and migrations; existing upload storage for attachments, with review-specific authorization while held

**Testing**: `./tools/test-backend` focused backend module, `./tools/test-js-with-node`, relevant Puppeteer e2e tests, event/API schema checks, and manual responsive UI verification

**Target Platform**: Zulip server and web app; responsive web app is the mobile-device target in this repository. Native mobile clients live outside this checkout.

**Project Type**: Django web service and single-page web application

**Performance Goals**: Queue ordered oldest first with indexed status/channel/creation fields; cap bulk actions at 50; enforce the 20-pending-item sender cap safely under concurrent sends; bound classifier requests to 10 seconds plus one retry after 30 seconds for connection/server errors; reviewer email digests no more often than every 10 minutes.

**Constraints**: Held content must never enter ordinary `Message`/`UserMessage` storage or fanout before approval. This keeps it out of normal history, search, unread counts, notifications, and retrieval paths. Only sender, authorized channel reviewers, and current hand-off recipients may fetch it. Attachments require the same access checks. Email action tokens are bearer capabilities and must be revocable when an item is resolved, withdrawn, or expired. Rejected content and its attachments are removed after 30 days; unresolved items expire after 14 days. API/event additions must follow Zulip's API changelog and compatibility conventions.

**Scale/Scope**: Channel and organization settings; pending message lifecycle; unified reviewer queue and hand-off; bulk review; email and mobile push notifications; email action links; optional organization/channel classifier; review history and organization audit entries; responsive web UI. Native mobile application UI is outside this checkout.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders and no ratified project principles. **PASS with no constitution-specific gates to apply.** This plan follows the repository's contribution rules: preserve message privacy, use established Django/action/event/worker patterns, document API and user-facing changes, and add focused tests during implementation.

The feature introduces sensitive authorization paths for review content, attachments, classifier egress, and unauthenticated email actions. Implementation requires a security-focused review of these paths before release. Migrations must follow Zulip's online-migration rules.

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── review-api.md
```

### Source Code (repository root)

```text
zerver/
├── models/message_review.py          # Review policy, held items, events, links, classifier config
├── actions/message_review.py         # Atomic lifecycle transitions and authorized event generation
├── lib/message_review.py             # Policy evaluation, access checks, queue helpers
├── views/message_review.py           # Web/API endpoints and email action page
├── worker/message_review.py          # Classifier, notification, expiry, and cleanup processing
├── migrations/                       # Online-safe review schema migrations
├── tests/test_message_review.py      # Permissions, transitions, retention, email, classifier
└── openapi/zulip.yaml                # Public REST/event contracts where exposed

web/
├── src/message_review.ts             # Queue, status, and action client behavior
├── src/navigation_views.ts           # Review queue navigation registration
├── src/settings_org.ts                # Open-signup suggestion for the main channel
├── templates/message_review/         # Queue, item, and sender-state templates
├── styles/message_review.css         # Responsive review UI styles
├── tests/message_review.test.ts      # Client and event behavior
└── e2e-tests/                        # End-to-end review flows

templates/zerver/emails/              # Sender and reviewer notification templates
starlight_help/src/content/docs/       # Message Review help-center article
api_docs/                             # REST/event contract and changelog documentation
```

**Structure Decision**: Follow Zulip's existing single-repository Django and web-app structure. Models, mutations, views, and workers live in their corresponding `zerver/` areas; browser UI uses `web/src`, Handlebars templates, and CSS. User-facing help content belongs in Starlight MDX. The structure is provisional at symbol/file granularity and should be aligned with neighboring modules when implementation begins.

## Constitution Check (post-design)

**PASS**. The design keeps pending content out of ordinary message fanout and query paths, uses existing action-layer transactions and event delivery, reuses group/audit/queue/email conventions, and gives each state transition a focused test surface. No additional project or service is proposed. The security review and migration deployment constraints above remain implementation gates.

## Complexity Tracking

No constitution violations identified. The separate held-message store and lifecycle worker are necessary to meet the privacy and retention requirements without broad filtering changes across ordinary message retrieval.
