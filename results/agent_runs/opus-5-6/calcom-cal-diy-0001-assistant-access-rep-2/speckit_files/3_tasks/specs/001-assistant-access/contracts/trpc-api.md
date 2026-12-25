# Contract: `viewer.assistants` Router

New router in `packages/trpc/server/routers/viewer/assistants/`, mounted at `/api/trpc/assistants`. Inputs are Zod
schemas; outputs are DTOs from `packages/lib/dto/`. Unless marked, procedures need a normal session, are refused
while acting, and return `NOT_FOUND` when the feature is off.

## Principal

| Procedure | Input | Output and rules |
|---|---|---|
| `principal.list` | none | Active assistants (id, name, email, avatar, granted and effective level, label, start, last activity); pending invitations (address, level, label, expiry, code, code expiry). Replaces codes with under 10 minutes left |
| `principal.invite` | `email`, `level`, `label?` | Creates and emails. `BAD_REQUEST` for own address, level above maximum, or limit reached |
| `principal.resend` | `delegationId` | New link, code and 14-day expiry |
| `principal.cancelInvite` | `delegationId` | Pending only |
| `principal.update` | `delegationId`, `level?`, `label?` | Active only |
| `principal.remove` | `delegationId` | Ends access, emails the assistant |
| `principal.activity` | `cursor?`, `limit` (up to 50) | Last 90 days: assistant, action, booking title and uid, route, time |

A delegation belonging to someone else is `NOT_FOUND`.

## Joining

| Procedure | Input | Output and rules |
|---|---|---|
| `join.previewLink` | `token` | Principal name, avatar, level. No sign-in needed; changes nothing |
| `join.acceptLink` | `token` | Requires sign-in |
| `join.previewCode` | `code` | As above; a wrong code counts |
| `join.acceptCode` | `code` | Checked again; a wrong code counts |

| Case | Response |
|---|---|
| Accepted, cancelled, replaced or expired link | `INVITATION_INVALID` |
| Wrong, expired or used code | `CODE_INVALID`, identical in all three cases |
| Blocked user or instance | `TOO_MANY_REQUESTS` with `retryAt`; the code is not checked |
| Own invitation | `OWN_INVITATION` |
| Already assisting this principal | `ALREADY_ASSISTING`; the invitation stays pending |

## Assistant

| Procedure | Input | Output and rules |
|---|---|---|
| `assistant.navigation` | none | Principals for the menu and whether to show the inbox. Empty, not an error, when the feature is off |
| `assistant.list` | none | People I assist, with levels and notification settings (masked address) |
| `assistant.leave` | `delegationId` | |
| `assistant.updateNotifications` | `delegationId`, `chat?` (`product`, `url`, or null), `events?`, `digestEnabled?` | Omitting `chat` keeps the saved address. Destination is checked on save |
| `assistant.sendSample` | `delegationId`, `chat?` | `{ status, body, latencyMs }`; body is plain text up to 1,000 characters. Tests an unsaved address if given |
| `acting.current` | none | Allowed while acting: principal name, avatar, level, permitted sections |

## Inbox

Every action takes `bookingUid`, finds the active delegation from **that booking's organizer** to the caller, and
runs the existing handler as the principal with server-built attribution. No delegation gives `NOT_FOUND`.

| Procedure | Input |
|---|---|
| `inbox.list` | `view` (`needs_action` by default, `upcoming`, `cancelled`), `delegationIds?`, `dateRange?`, `cursor?`, `limit` (up to 100) |
| `inbox.confirm` | `bookingUid` |
| `inbox.decline` | `bookingUid`, `reason` |
| `inbox.requestReschedule` | `bookingUid`, `reason?` |
| `inbox.cancel` | `bookingUid`, `reason?`, `scope` (`this`, `remaining`) |
| `inbox.addGuests` | `bookingUid`, `guests` |
| `inbox.changeLocation` | `bookingUid`, `location`, `credentialId?` (must be the principal's) |
| `inbox.locationOptions` | `bookingUid` |
| `inbox.markNoShow` | `bookingUid`, `attendees?`, `noShowHost?` |

Rows contain the principal (delegation id, name, avatar), booking uid, title, times, status, attendees, answers,
location, event type and `allowedActions`. Reschedule opens the existing `/reschedule/[uid]` page, where the server
attributes the change. A conflicting action returns `CONFLICT` with `currentStatus`.

## Calendar

| Procedure | Input | Output |
|---|---|---|
| `calendar.week` | `delegationId`, `weekStart`, `eventTypeId?` | `{ timeZone, available: {start,end}[], busy: {start, end, bookingTitle?}[] }` |
| `calendar.eventTypes` | `delegationId` | `{ id, title, length }[]` |

Nothing else about a calendar event is returned, including in errors. `bookingTitle` appears only for bookings the
principal organizes.

## Administration

`admin.getSettings` and `admin.updateSettings` (`maxLevel`, `maxAssistantsPerPrincipal`, `approvedChatHosts`) use
`authedAdminProcedure`. They work while the feature is off, so it can be set up first. The switch itself is the existing flag.

## Session switch

`useSession().update({ assistantSwitch: { delegationId } })`, or `{ assistantSwitch: null }` to return. The server
verifies the delegation; other values are ignored. The client then does a full page load.
