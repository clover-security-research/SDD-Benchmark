# Contract: tRPC router `viewer.polls` (signed-in owner)

Location: `packages/trpc/server/routers/viewer/polls/`. All procedures are `authedProcedure` and return `404` when `meeting-polls` is off. Handlers are thin and call DI-resolved services. Errors come from services as `ErrorWithCode`.

| Procedure | Input (Zod) | Output | Notes |
|---|---|---|---|
| `create` | title, description?, durationMinutes, location?, type, visibility, access, deadline?, autoFinalize, peoplePerTime, timesPerParticipant, showOnBookingPage, sourceEventTypeId?, times[3..10] | `{ uid, url }` | Enforces open-poll limit. Priced source event types produce `notices: ["PRICE_IGNORED"]`. |
| `update` | uid + partial of create | PollDto | Time edits return warnings if answers or claims exist (FR-039). |
| `list` | `{ status?, cursor? }` | PollListItemDto[] | Owner's polls only. Cursor-paginated. |
| `get` | uid | OrganizerPollViewDto | For the editor and management page. |
| `close` | uid | PollDto | |
| `duplicate` | uid, `copyInviteList` (default false) | `{ uid }` | Copies settings and times only. |
| `delete` | uid | `{ ok }` | Owner only; bookings stay (FKs SetNull). |
| `getEventTypePrefill` | eventTypeId | duration, location, bookingFields, `hasPrice` | Backs "Create poll from this event type". |
| `getCapabilities` | none | `{ enabled, calendarCheck, maxParticipants, maxOpenPolls }` | Drives the UI. |

Co-organizer actions go through the HTTP API, because co-organizers have no session.

Availability overlay for the editor's week view reuses the existing `viewer.availability` and schedule endpoints. No new availability API.
