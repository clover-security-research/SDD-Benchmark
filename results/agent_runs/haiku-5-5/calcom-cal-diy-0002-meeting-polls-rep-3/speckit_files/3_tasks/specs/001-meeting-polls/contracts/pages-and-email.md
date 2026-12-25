# Contract: Pages, embed, public page link, and email

## Routes (Next.js App Router, `apps/web`)

| Route | Purpose | Permission checks | Requirements |
|---|---|---|---|
| `/poll/[pollId]` | Poll page for owners, co-organizers, participants and visitors. Accepts `?t=<personal-token>`. | In `page.tsx` (CLAUDE.md), via the same role resolution as the tRPC procedures. Not in `layout.tsx`. | FR-004, FR-023, FR-059, FR-063 |
| `/poll/[pollId]` with embed params | Same page in an iframe, through the existing embed mechanism (`packages/embeds`). Same content and permissions. | Same as above | FR-063 |
| `/poll/new` (or a modal from the event types page) | Owner's create form. Entry point from "Create poll" on the event types listing and from the Bookings page. | Signed-in only; redirects otherwise | FR-001, FR-003 |

`page.tsx` sends only the DTO for the resolved role to the client. The client never receives the full owner DTO unless the role is owner or co-organizer.

Response headers on `/poll/*`: `Referrer-Policy: no-referrer`; no third-party scripts or images, so personal tokens do not leak through referrers (spec Assumptions line 363). The token is removed from the address bar after load with `history.replaceState`.

## Public booking page link (FR-062)

The owner's public page under the event type shows "Vote on a time →" linking to `/poll/<id>` for the most recent OPEN poll with `sourceEventTypeId` equal to that event type. Query uses the index `@@index([sourceEventTypeId, status])`. No link when none is open (spec scenario 2). Implemented in `apps/web/modules/users/...` with a read through the feature service, not by importing Prisma in the view.

## Feature flag

- Flag key: `meeting-polls` (research R-9).
- Flag off: `/poll/*` renders "This poll is no longer available"; tRPC procedures return `NOT_FOUND`; the public-page link is hidden; no data is deleted (FR-067).

## Emails (`packages/emails`)

| Template | Recipient | Contents | Requirements |
|---|---|---|---|
| `meeting-poll-invitation` | Invitee | Poll title, personal link `/poll/<id>?t=<token>`, optional organizer message | FR-017, FR-064 |
| `meeting-poll-personal-link` | Participant (new row via self-save) | Personal link and "Edit my answers" note | FR-022, FR-064 |
| `meeting-poll-answers-changed` | Row's email (every answer change) | Time of change and a link to review. No answer details beyond the change time. | FR-026, FR-064 |
| `meeting-poll-co-organizer-added` | New co-organizer | Owner asked them to help organize; personal link | FR-036, FR-064 |
| `meeting-poll-finalized` | All attendees and the owner | Booked time, poll title, description, location, and an attached `.ics` generated with the `ics` package | FR-043, FR-064 |
| `meeting-poll-deadline-reminder` | Owner | Deadline passed; nothing booked because no time had Yes answers (only sent when that case occurs) | FR-053, FR-064 |

Booking confirmations (claims and finalize) use the existing booking emails (FR-047, FR-064). No new booking template.

Emails are sent through the existing `emails` feature flag path (`packages/emails/email-manager.ts`) and respect the instance's email settings.

## Calendar-check input (participant UI)

- Text field for a link, with a note that the link is used once and not kept.
- Result view: list of proposed times with pre-filled Yes / If need be / No, each editable (FR-028).
- Error view: "We couldn't read this as a calendar" followed by the preview text in a `<pre>` element, truncated to 300 characters (FR-032, SC-010).

## Embed

Reuses `packages/embeds` and the `embed-snippet`. No new embed package. Embed mode hides the owner panel for non-owners and keeps the same permission model (FR-063).

## i18n

All strings above go in `packages/i18n/locales/en/common.json`. Visibility label, answer labels ("Yes", "If need be", "No") and the invited-only message are translatable (spec Q2).
