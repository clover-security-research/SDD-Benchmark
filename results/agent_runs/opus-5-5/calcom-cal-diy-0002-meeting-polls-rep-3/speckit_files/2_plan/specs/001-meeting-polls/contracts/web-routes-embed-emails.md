# Contract: Web routes, cookies, embed, emails, scheduled tasks, booking integration

## Pages (Next.js App Router)

Every `page.tsx` checks the `meeting-polls` flag and calls `notFound()` when it is off (FR-001). Permission checks live in `page.tsx`, never in `layout.tsx`.

| URL | File | Access | Notes |
|-----|------|--------|-------|
| `/bookings/polls` | `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` | signed in | Poll list (owner). "Polls" tab added to the bookings tab bar |
| `/bookings/polls/new` | `…/bookings/polls/new/page.tsx` | signed in | Editor; `?eventTypeId=` prefill (US9) |
| `/bookings/polls/<uid>` | `…/bookings/polls/[uid]/page.tsx` | owner (session) | Redirects to `/poll/<uid>`, which shows the management panel for organizers. Kept as a stable link target from the bookings list |
| `/poll/<uid>` | `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx` | anyone with the link | `metadata.robots = { index: false, follow: false }`, `Referrer-Policy: no-referrer` (FR-007). Renders the participant view, or the management panel for organizers |
| `/poll/<uid>?p=<token>` | same | personal link | Client calls `polls.redeemToken`, then `router.replace` without `p` |
| `/poll/<uid>/embed` | `…/poll/[uid]/embed/page.tsx` | embed | `withEmbedSsrAppDir`, same component and procedures |
| `/settings/admin/polls` | `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx` | instance admin | FR-002 |

Polls are excluded from the sitemap and from any listing (FR-007). The only public exposure is the FR-041 link.

UI modules: `apps/web/modules/polls/` with `views/` (`polls-listing-view.tsx`, `poll-editor-view.tsx`, `poll-page-view.tsx`), `components/` (`PollGrid`, `SignupSheet`, `FinalizeDialog`, `InviteDialog`, `ShareDialog` with QR from the existing `qrcode` dependency, `CalendarCheckDialog`, `ActivityPanel`, `TimeProposalWeekView`) and `hooks/` (tRPC hooks). Every string goes in `packages/i18n/locales/en/common.json` under `poll_*` keys.

## Cookie

| Name | Value | Attributes |
|------|-------|-----------|
| `cal-poll-<pollUid>` | the participant's personal token | `HttpOnly; Path=/; Max-Age=15552000` (180 d); `Secure` on HTTPS; `SameSite=Lax` on first-party pages, or `SameSite=None; Secure; Partitioned` when set from the embed |

The cookie is invalid once the token is rotated (**Reset link**) or the row is removed. It is then ignored and the visitor is treated as new (edge case).

## Embed

- Snippet usage: `<cal-poll uid="<pollUid>"></cal-poll>` after the standard embed snippet has loaded. Optional attributes are the same as `cal-inline` config (`data-cal-config` for theme and layout).
- `packages/embeds/embed-core/src/embed.ts` registers `customElements.define("cal-poll", PollElement)`. `PollElement` creates an inline iframe pointing at `<origin>/poll/<uid>/embed` through the existing inline embed machinery, so the existing embed events, theming and resizing all apply.
- The iframe gets the same data as the poll page. No extra embed-only API exists (FR-048, US7-2).

## Bookings list and public page

- Bookings created from polls carry `metadata.pollUid`. `BookingListItem` shows a "From poll" badge linking to `/bookings/polls/<pollUid>` (FR-042). The poll management panel links to `/booking/<bookingUid>`.
- `/<username>`: event types with an open, linked, `showOnBookingPage` poll render "Vote on a time →" pointing to `/poll/<latestUid>` (FR-041, research R16).
- Event type list item menu: a new item **Create poll from this event type** → `/bookings/polls/new?eventTypeId=<id>` (US9-1).

## Emails (`packages/emails/poll-email-service.ts`)

| Function | Trigger | Recipient | Content |
|----------|---------|-----------|---------|
| `sendPollInvitationEmail` | `invite` | invitee | poll title, owner name, optional message, personal link |
| `sendPollPersonalLinkEmail` | new row saved; existing-email save; `requestLink`; `resetLink` | that address | personal link; text "Use this link to update your answers" |
| `sendPollCoOrganizerEmail` | `setRole → CO_ORGANIZER` | co-organizer | subject "<Owner name> asked you to help organize '<Poll title>'", personal link |
| `sendPollFinalizedEmail` | finalize | participants who are not attendees | booked time, location, ICS attachment |
| `sendPollDeadlineReminderEmail` | `pollDeadlineReminder` task | owner | deadline, answer count, management link |
| `sendPollAutoFinalizeResultEmail` | `pollDeadline` task | owner | booked time, or "no time could be auto-selected" |

Booking confirmations and cancellations use the existing booking emails through `RegularBookingService` and `BookingCancelService`. Personal links in emails are the only place tokens leave the server.

## Scheduled tasks (legacy Tasker)

| Type | Payload | `scheduledAt` | `referenceUid` | Behaviour |
|------|---------|---------------|----------------|-----------|
| `pollDeadline` | `{ pollUid }` | `deadline` | `poll:<uid>:deadline` | GROUP + autoFinalize → `autoFinalize` (system actor); otherwise `close`. Idempotent |
| `pollDeadlineReminder` | `{ pollUid }` | `max(now, deadline − 24h)` | `poll:<uid>:reminder` | Skipped if the poll is no longer OPEN |

Tasks are rescheduled through `cancelWithReference` and then `create` whenever the deadline changes, and cancelled on close, finalize and delete.

## Webhooks and audit

- No new webhook triggers (FR-044). The existing `BOOKING_CREATED` and `BOOKING_CANCELLED` payloads include `metadata.pollUid`, since booking metadata is already part of the payload.
- Booking audit: `queueCreatedAudit` / `queueCancelledAudit` with the real actor (research R14), `context.pollUid`, and source `WEBAPP` (or `SYSTEM` for auto-finalize).
