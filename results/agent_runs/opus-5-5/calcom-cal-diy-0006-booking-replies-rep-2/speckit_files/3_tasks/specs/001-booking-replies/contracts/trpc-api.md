# Contract: tRPC procedures and settings fields

**Feature**: `001-booking-replies` | Requirements: FR-018, FR-021, FR-023, FR-033, FR-034 | Research: R12, R19, R20

All inputs are validated with zod schemas in sibling `*.schema.ts` files. Handlers are lazily imported (`(await import("./x.handler")).default(opts)`), following existing routers. Handlers call services from `packages/features/booking-replies` via DI containers. Services throw `ErrorWithCode`, which `errorConversionMiddleware` converts.

## 1. Host Conversation: `viewer.bookingReplies.*` (authedProcedure)

Router: `packages/trpc/server/routers/viewer/bookingReplies/_router.ts`, mounted in `viewer/_router.tsx`, endpoint `bookingReplies` added to `packages/trpc/react/shared.ts` and `apps/web/pages/api/trpc/bookingReplies/[trpc].ts`.

### `list` (query)

```ts
input:  { bookingUid: string }                       // z.string().min(1)
output: ConversationViewDto                          // data-model.md §8, host view: full identities
errors: NOT_FOUND  – booking does not exist
        FORBIDDEN  – ctx.user.id !== booking.userId (owner only; R19)
```

The output includes messages from the whole reschedule chain (R5) and `acceptingReplies` (R12 evaluated for this booking).

### `send` (mutation)

```ts
input:  { bookingUid: string, body: string }         // body: trimmed, 1..10_000 chars
output: { messageUid: string, relayed: boolean }
errors: NOT_FOUND, FORBIDDEN (as above)
        BAD_REQUEST  – Booking Replies not active for this booking (FR-033; acceptance 7.4)
// When the 50/day relay limit is reached the message is still saved and the call
// succeeds with relayed=false (no error), so the host can see why nobody was emailed.
```

Behaviour: `ConversationService.postHostMessage({ bookingId, userId, body, matchMethod: "PANEL" })` follows the same relay path, recipients and visibility as a host email reply (FR-023). Text in the panel is **never** parsed as a command; only email replies carry commands (FR-007 scope).

## 2. Participant Conversation: `viewer.public.bookingReplies.list` (publicProcedure)

Router: added to `packages/trpc/server/routers/publicViewer/_router.tsx`.

```ts
input:  { bookingUid: string, seatReferenceUid?: string }
output: ConversationViewDto | null                   // participant view; null ⇒ panel hidden
```

| Booking | Input | Result |
|---|---|---|
| Not found | — | `null` (does not reveal existence) |
| Non-seated | `bookingUid` | All messages with `visibleToParticipants = true`. Labels and emails as the booking page already shows them. |
| Seated | `seatReferenceUid` resolves to a live seat on this booking | Session-wide messages, filtered by `visibility.ts`. Hidden seat attendees appear as the neutral label. The participant line is host + count when `seatsShowAttendees` is off. `isOwn` is true for the viewer's messages. |
| Seated | no or invalid `seatReferenceUid` | `null` |
| Any | Feature inactive | Existing messages still returned (acceptance 7.4), `acceptingReplies: false` |

The procedure is rate-limited with `checkRateLimitAndThrowError({ rateLimitingType: "common", identifier: "bookingReplies.list:" + ip })`. OUTSIDE messages are never included (D7).

## 3. Admin: `viewer.admin.bookingReplies.*` (authedAdminProcedure)

Router: `packages/trpc/server/routers/viewer/admin/bookingReplies/_router.ts`, added to `viewer/admin/_router.ts`.

### `getConfig` (query)

```ts
output: {
  enabled: boolean,                   // inbound domain set AND flag on
  featureFlagEnabled: boolean,
  inboundDomain: string | null,
  provider: "postmark" | "mailgun" | "sendgrid" | "mta" | null,
  paths: Array<{ provider: "postmark"|"mailgun"|"sendgrid"|"mta", credentialConfigured: boolean, webhookUrl: string }>,
  mtaSecretMasked: string | null,     // e.g. "••••••••3f9a"
}
```

### `revealMtaSecret` (mutation)

```ts
output: { secret: string }            // only when BOOKING_REPLIES_MTA_SECRET is set; else NOT_FOUND
```

The call is logged as an event with the admin user id and no value.

### `listInboundLog` (query)

```ts
input:  { limit?: number }            // default 50, max 50
output: InboundEmailLogEntryDto[]     // newest first; no bodies, tokens masked
```

Page guard: `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` checks `session.user.role === "ADMIN"` and otherwise calls `redirect`/`notFound`. A non-admin calling the procedures gets `UNAUTHORIZED`/`FORBIDDEN` from `authedAdminProcedure` (acceptance 6.6).

## 4. Settings fields on existing procedures

| Procedure | File | Change |
|---|---|---|
| `viewer.me.updateProfile` | `packages/trpc/server/routers/viewer/me/updateProfile.schema.ts` | Add `bookingRepliesEnabled: z.boolean().optional()` |
| `viewer.me.get` | `.../me/get.handler.ts` and `UserRepository` select | Return `bookingRepliesEnabled` |
| `viewer.eventTypes.update` | `packages/trpc/server/routers/viewer/eventTypes/types.ts` (`BaseEventTypeUpdateInput`) | Add `bookingRepliesEnabled: z.boolean().optional()`. The update handler already spreads scalars. |
| Event type selects | `packages/lib/server/eventTypeSelect.ts`, `packages/prisma/selects/event-types.ts`, `eventTypeRepository.ts`, `allManagedEventTypeProps` in `packages/prisma/zod-utils.ts` | Include the field |

UI (strings in `packages/i18n/locales/en/common.json`):

- **Settings → General**: a `SettingsToggle` labelled `booking_replies_host_setting_title` ("Let people reply to booking emails"), in `apps/web/modules/settings/my-account/general-view.tsx`.
- **Event type → Advanced**: a `SettingsToggle` labelled `booking_replies_event_type_setting_title` ("Booking Replies"), in `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`, with `shouldLockDisableProps("bookingRepliesEnabled")`.
- Both toggles are shown only when Booking Replies is available on the instance (inbound domain set **and** `booking-replies` flag on). `viewer.me.get` returns a computed `bookingRepliesAvailable: boolean` for this, so the client never learns the inbound domain or credentials.
