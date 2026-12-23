# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

## Summary

Add a booking-scoped Conversation that accepts replies from booking emails and from the host booking view. Booking emails use an opaque, stable reply address on the configured inbound domain while retaining Cal.diy's configured sender. Provider webhooks normalize into one inbound message contract; a booking-replies service handles safe matching, sender roles, command authorization, message persistence, relay delivery, and status recording. Email commands delegate to the existing booking lifecycle behavior. Host and event-type settings control availability, with an operator view for effective inbound configuration and recent processing outcomes.

## Technical Context

**Language/Version**: TypeScript (strict), current repository toolchain

**Primary Dependencies**: Next.js App Router route handlers; tRPC; Prisma; existing Nodemailer email templates and `@trigger.dev/sdk` tasker pattern for outbound relays

**Storage**: PostgreSQL via Prisma; booking-linked conversation messages, stable reply-address tokens, inbound processing metadata, per-booking daily relay counters, and typed host/event settings

**Testing**: Existing Vitest unit and integration test conventions in `packages/features`, `packages/trpc`, `packages/emails`, and `apps/web`; provider contract tests for request normalization and signature checks

**Target Platform**: Cal.diy web application and its configured inbound email provider or operator mail server

**Project Type**: Yarn/Turbo TypeScript monorepo web application

**Performance Goals**: At least 95% of accepted replies visible and delivered within two minutes; cap relay at 50 messages per booking per UTC day; return an inbound provider acknowledgement after durable receipt/processing handoff

**Constraints**: 10,000-character retained message maximum; 30-day inbound troubleshooting retention; operator records do not store message bodies; no active reply address in email when replies are disabled or inbound domain is absent; provider requests must be authenticated before processing

**Scale/Scope**: Booking-scoped conversations shared by all seats in one time slot; recent inbound status page limited to 50 records; no traffic volume baseline is specified, so queries and idempotency are indexed by booking, provider message identifier, and receive time

## Constitution Check

The checked-in constitution contains only unfilled template placeholders and no ratified principles or gates. No constitution-specific gate can be evaluated; repository `AGENTS.md` guidance supplies the applicable implementation constraints. Post-design re-check: the selected data model, access checks, and integration points remain within the repository's typed Prisma, service-layer, and UI conventions; no new constitution conflict is introduced.

| Gate | Result | Basis |
|---|---|---|
| Type-safe, repository-native design | PASS | TypeScript, tRPC, Prisma, App Router, and existing mail/tasker patterns are used. |
| Privacy and permission boundaries | PASS | Conversation reads use existing booking access rules; participant visibility is filtered using current event settings; admin status excludes body content. |
| Reuse existing business behavior | PASS | Cancellation, confirmation, decline, and outgoing mail paths are reused or extracted as shared services instead of duplicating state changes. |
| Complexity and scope | PASS WITH DELIVERY SLICING | The feature spans schema, email, API, webhook, and UI layers. Implementation should be split by dependency layer to follow the repository's small-PR guidance. |

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── inbound-email-webhook.md
│   └── conversation-api.md
└── tasks.md
```

### Source Code (repository root)

```text
apps/web/
├── app/api/webhooks/booking-replies/[provider]/route.ts
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx
└── modules/bookings/
    ├── components/BookingConversation.tsx
    ├── components/BookingDetailsSheet.tsx
    └── views/bookings-single-view.tsx

packages/
├── emails/
│   ├── email-manager.ts
│   └── templates/booking-conversation-message-email.ts
├── features/
│   └── booking-replies/
│       ├── lib/             # provider adapters, matching, parsing, authorization
│       ├── services/        # message, command, relay, and retention services
│       └── repositories/    # select-based Prisma access
├── prisma/
│   ├── schema.prisma
│   └── migrations/
└── trpc/server/routers/viewer/
    ├── bookings/             # conversation read/write procedures
    └── admin/                # operator status/config query
```

Settings and UI integration also touches `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx` and its existing event-type update path, and the host account settings at `apps/web/modules/settings/my-account/general-view.tsx` / `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/general/actions.ts`. The participant booking page uses `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` and SSR data from `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`.

**Structure Decision**: Extend the existing monorepo rather than add a separate service. Put domain logic in a focused `packages/features/booking-replies` feature area, expose authenticated UI operations through the viewer tRPC router, receive provider posts in an App Router webhook route, add booking mail headers through the existing email subsystem, and surface the operator page under the existing admin layout. Persisted conversation messages are distinct from `BookingInternalNote`, which is host-only.

## Design Decisions

- Configure inbound provider, domain, and provider credentials through server-only deployment configuration and the provider's own console. The admin page reports the effective provider/domain, required DNS and webhook steps, and recent statuses; it never reads or returns provider secrets. Self-hosted mail servers forward to the documented generic authenticated webhook contract.
- Store one immutable opaque reply token per booking and use the configured inbound domain when rendering the address. Keep the token out of booking API responses. Add the booking UID to booking-related email subjects as the stable booking number used for safe fallback matching.
- Put inbound provider differences in adapters that validate the raw request and normalize supported JSON/form payloads into a shared message envelope. Match and persist accepted text in the Conversation before acknowledging; inbound status rows stay body-free, and queued command/relay work carries only a persisted message ID.
- Match in required order: validated reply token, one unambiguous booking UID in subject, then known `In-Reply-To`/`References` message linkage. If sources conflict or produce multiple bookings, do not attach the reply. Store outbound message IDs with their booking for the third matching path.
- Resolve role by case-insensitive exact mailbox comparison against the booking's current host account addresses (primary and recognized verified secondary addresses), attendee/guest addresses, and seat attendee addresses. Provider sender-authentication data is recorded as a signal; it does not independently discard an otherwise genuine reply. Only a role explicitly permitted by the spec may execute a command.
- Save incoming and host-authored messages through one message service. Email relays are individually addressed, exclude the sender, apply seated-event and organizer visibility before rendering any names or addresses, and use the same booking reply address. A daily booking counter enforces the 50-relay cap atomically.
- Persist one message record for each accepted reply, including command text/outcome when applicable, so the Conversation and audit view can explain the action. Commands invoke the shared cancellation/confirmation/decline lifecycle services and preserve the replying email as actor context.
- Host-wide reply setting is a boolean defaulting to enabled; event-type setting is nullable, where null inherits the host setting and explicit values override it. Effective availability is the configured inbound domain plus the resolved event setting (`event override ?? host setting`).
- For a seated attendee's `CANCEL`, resolve the sender to that attendee's `BookingSeat` and pass its `referenceUid` into the existing cancellation path so only that seat is cancelled. A host cancellation continues through the normal whole-booking path.
- A message body is extracted from provider-stripped text where available, otherwise parsed from text/HTML with quoted history removed, normalized to readable plain text, then truncated to 10,000 characters. Attachments are not stored or relayed; their count is included in the conversation and recipient notice.
- Ignore automatic, out-of-office, and bounce messages before message creation. Processing is idempotent on provider message ID plus destination; the fallback key is a stable digest when the provider omits an ID. Inbound operational rows contain no body and expire after 30 days.

## Complexity Tracking

No constitution gate violations were identified. The implementation spans several layers and should be delivered as separate schema/domain, inbound and email integration, and UI/settings/admin slices, each below the repository's PR size limits where practical.
