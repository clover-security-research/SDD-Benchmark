# Contract: Web routes, cookies, embed and UI integration points

**Feature**: `001-meeting-polls` | API: [trpc-polls.md](./trpc-polls.md)

## Routes

| URL | File | Auth | Notes |
|-----|------|------|-------|
| `/bookings/polls` | `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` | Session required (check in `page.tsx`, redirect to `/auth/login`) | Polls list (US10-1). Static segment takes precedence over `bookings/[status]`. Tab "Polls" added in `apps/web/modules/bookings/hooks/useBookingStatusTab.ts`. Flag off → `notFound()`. |
| `/bookings/polls/new[?eventTypeId=<id>]` | `…/bookings/polls/new/page.tsx` | Session | Editor; `eventTypeId` prefill via `polls.prefillFromEventType` (ownership enforced server-side) |
| `/bookings/polls/<uid>` | `…/bookings/polls/[uid]/page.tsx` | Session (owner) | Management panel for the owner; non-owner → `notFound()` |
| `/poll/<uid>` | `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx` | None | Public poll page. Renders participant view, or management panel when the resolved actor is owner/co-organizer. `export const dynamic = "force-dynamic"`. Metadata `robots: { index: false, follow: false }` (FR-027). Unknown uid or flag off → `notFound()`. |
| `/poll/<uid>?p=<token>` | same | None | Client calls `polls.identify` then `router.replace("/poll/<uid>")` to drop the token (US3-5) |
| `/poll/<uid>/embed` | `…/poll/[uid]/embed/page.tsx` | None | `withEmbedSsrAppDir`; same view; `robots` noindex (FR-052) |
| `/settings/admin/polls` | `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/polls/page.tsx` | Admin role check in `page.tsx` | Instance poll settings (FR-047) |

Polls are excluded from sitemaps and any search/listing (no change needed: none of these enumerate polls). No poll data is rendered into the HTML for crawlers beyond the viewer-specific DTO.

## Cookie contract

| Name | Value | Attributes |
|------|-------|-----------|
| `cal_poll_<pollUid>` | participant personal token | `HttpOnly; Path=/; Max-Age=15552000` (180 days); `Secure; SameSite=None` on HTTPS, `SameSite=Lax` otherwise |

Set only by `polls.identify` and `polls.saveAnswers` (row creation). Cleared by `polls.forget` or when it no longer resolves to a row. Never readable by page scripts.

## Public booking page link (FR-040)

- Loader: `apps/web/server/lib/[user]/getServerSideProps.ts` adds `pollLinks: Record<eventTypeId, pollUid>` from `PollRepository.findLatestListedOpenByEventTypeIds` when the flag is on.
- View: `apps/web/modules/users/views/users-public-view.tsx` renders `<a href="/poll/<uid>">{t("vote_on_a_time")} →</a>` as a sibling below the event-type card (not nested in the card `<Link>`). Absent when `showOnBookingPage` is false (default).

## Bookings list link (FR-041)

- `apps/web/components/booking/BookingListItem.tsx` → `BookingItemBadges`: if `metadata.pollUid` → badge `t("from_poll")` linking to `/bookings/polls/<pollUid>` (owner) — rendered only for the booking owner's list. Poll panel shows "View booking" → `/booking/<bookingUid>`.

## Event type entry points (FR-002)

- `apps/web/modules/event-types/views/event-types-listing-view.tsx` dropdown and `apps/web/modules/event-types/components/EventTypeLayout.tsx` header: item `t("create_poll_from_event_type")` → `/bookings/polls/new?eventTypeId=<id>`. Shown only when the flag is on and the user owns the event type.

## UI components (apps/web/modules/polls)

| Component | Purpose |
|-----------|---------|
| `views/polls-list-view.tsx` | List with title, type, status, participant count, deadline; actions menu |
| `views/poll-editor-view.tsx` | Form (react-hook-form + Zod schema shared with API), week view (`modules/calendars/weeklyview` Calendar) with dashed outline for out-of-availability times (FR-003), paid-event notice (FR-004) |
| `views/poll-public-view.tsx` | Answer grid / sign-up sheet, identity bar ("Edit my answers", "Not you?"), pending-answers banner, finalized banner, closed banner, timezone switcher |
| `components/PollGrid.tsx` | Renders a `PollParticipantViewDto` or organizer DTO; organizer "View as participant" passes the organizer DTO through the shared `projectForParticipant()` (from `packages/features/polls/lib/pollView.ts`, isomorphic) — no refetch (FR-026) |
| `components/FinalizeDialog.tsx` | "Book this time" / "Book another time", attendee checklist + extra attendees |
| `components/InviteDialog.tsx`, `ShareDialog.tsx` (link copy + QR via `qrcode` data URL, download PNG, print) |
| `components/CalendarCheckDialog.tsx` | URL input, result prefill, error states with preview as plain text |
| `components/ActivityPanel.tsx` | FR-054 |
| `hooks/usePollActor.ts` etc. | tRPC hooks (must live in apps/web, not packages/features) |

All strings via `useLocale().t` with keys added to `packages/i18n/locales/en/common.json` (snake_case, `poll_` prefix where not generic). Answer labels: `poll_answer_yes`, `poll_answer_if_need_be`, `poll_answer_no`.

## Emails (packages/emails)

| Template | Trigger | Recipient | Content |
|----------|---------|-----------|---------|
| `PollInvitationEmail` | invite / resend | invitee | poll title, owner name, optional message (plain text), personal link |
| `PollPersonalLinkEmail` | new row; FR-015 "already answered" | participant | personal link |
| `PollCoOrganizerEmail` | `setRole → CO_ORGANIZER` | co-organizer | "{{name}} asked you to help organize '{{title}}'", personal link |
| `PollFinalizedEmail` | finalize | all participants with an email | booked time (recipient TZ if known else owner TZ), ICS attachment |
| `PollDeadlineReminderEmail` | task 24h before deadline | owner | link to panel |
| `PollAutoFinalizeFailedEmail` | auto-finalize with no YES | owner | poll closed, link to panel |

Standard booking confirmation/cancellation emails come from the booking path, not these templates.

## Background tasks (packages/features/tasker)

| Task type | Payload | Scheduled | Handler |
|-----------|---------|-----------|---------|
| `pollDeadline` | `{ pollUid, deadline: ISO }` | `scheduledAt = deadline`, `referenceUid = pollUid` | No-op unless poll still has that deadline and is OPEN. GROUP+autoFinalize → finalize via system actor (tie → earliest), else CLOSED + email. SIGNUP/other → CLOSED. |
| `pollDeadlineReminder` | `{ pollUid, deadline: ISO }` | `deadline − 24h` (skipped if in the past) | Email owner if deadline unchanged and poll OPEN |

Rescheduling: on deadline change, `tasker.cancelWithReference(pollUid, type)` for both types then recreate.

## Webhooks / booking metadata (FR-051)

No new triggers. Bookings created by polls carry `metadata.pollUid` (string) and flow through existing `BOOKING_CREATED` / `BOOKING_CANCELLED` payloads unchanged.
