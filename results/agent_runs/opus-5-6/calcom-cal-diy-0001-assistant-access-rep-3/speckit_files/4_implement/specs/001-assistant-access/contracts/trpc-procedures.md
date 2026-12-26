# Contract: `viewer.assistantAccess` Procedures

New router at `packages/trpc/server/routers/viewer/assistantAccess/`, with its endpoint at
`apps/web/pages/api/trpc/assistantAccess/[trpc].ts`. Every procedure checks the flag, uncached, and returns `NOT_FOUND` when it is off.
All ids are checked against the caller; an id belonging to someone else returns the same `NOT_FOUND` as a missing one.

Unless marked **self**, these procedures are refused while acting-as.

## Principal

| Procedure | Input | Output and rules |
|---|---|---|
| `listAssistants` | none | Active: id, name, avatar, level, effective level, label, start, last activity, chat product and server. Pending: id, email, level, label, code (null if disabled), expiry |
| `invite` | `email`, `level`, `label?` | The pending row. Refuses own email, a level above the maximum, the assistant limit and the daily email limit |
| `resendInvitation` | `delegationId` | New link, code and expiry; counts toward the daily limit |
| `regenerateCode` | `delegationId` | New code; link and expiry unchanged |
| `cancelInvitation` | `delegationId` | |
| `updateAssistant` | `delegationId`, `level?`, `label?` | Applies from the next request |
| `removeAssistant` | `delegationId` | Emails the assistant |
| `listActivity` | `cursor?`, `assistantUuid?` | Last 90 days, 50 per page |

## Assistant

| Procedure | Input | Output and rules |
|---|---|---|
| `getInvitation` | `token` | Principal's name and avatar, level, expiry, whether the caller's email matches. Any unusable token gives the same `NOT_FOUND` |
| `acceptInvitation` | `token` | Delegation id |
| `joinWithCode` | `principal` (email or username), `code` | Delegation id. Every failure is `BAD_REQUEST` with `assistant_join_failed`; only the caller's own hourly limit gives `TOO_MANY_REQUESTS` |
| `listPrincipals` (**self**) | none | Delegation id, principal's uuid, name, avatar, effective level |
| `getActingAs` (**self**) | none | Current state, for the banner and menu |
| `leave` | `delegationId` | |
| `getPreferences` | `delegationId` | Product, server, digest, events, last delivery. Never the address |
| `updatePreferences` | `delegationId`, `chat?` (`{ product, url }` or null), `digestEnabled?`, `events?` | Address checked against the destination rules before saving |
| `sendSampleMessage` | `delegationId`, `chat?` | Status and up to 1,000 characters of plain text. For a refused destination: a reason only. Uses the saved address if `chat` is omitted. 10 per hour, together with refused addresses in `updatePreferences` |

## Inbox

| Procedure | Input | Output and rules |
|---|---|---|
| `inbox.list` | `principalUuids?`, `view` (`needs_action`, `today`, `upcoming`, `cancelled`), `from?`, `to?`, `cursor?` | Up to 50 rows with principal, booking details, status and `allowedActions`. One query across all principals; unknown principals are ignored |
| `inbox.confirm` | `bookingUid`, `wholeSeries?` | |
| `inbox.decline` | `bookingUid`, `reason?`, `wholeSeries?` | |
| `inbox.requestReschedule` | `bookingUid`, `reason?` | |
| `inbox.cancel` | `bookingUid`, `reason?`, `scope` (`one`, `remaining`) | Reason required when the event type requires it from hosts |
| `inbox.addGuests` | `bookingUid`, `guests[]` | |
| `inbox.changeLocation` | `bookingUid`, `location`, `credentialId?` | Credential must be the principal's |
| `inbox.markNoShow` | `bookingUid`, `attendees?`, `noShowHost?` | Only once the meeting has started |
| `inbox.locationOptions` | `bookingUid` | |
| `inbox.calendarWeek` | `principalUuid`, `weekStart` | `{ timeZone, workingHours[], busy: { start, end }[], bookings: { uid, title, start, end, status }[] }` and nothing else |

**Reschedule** has no procedure: the inbox opens the existing reschedule page, which offers free slots.

**Action errors**: `NOT_FOUND` if the booking is missing or its organizer has no usable delegation to the caller, with identical
wording. `CONFLICT` with the current status if it was already handled. `BAD_REQUEST` for event-type rules.

**Series**: with `wholeSeries` or `remaining`, the server takes the series id from the booking and changes only the bookings of that
organizer.

## Admin (`authedAdminProcedure`)

| Procedure | Input | Rules |
|---|---|---|
| `admin.getSettings` | none | |
| `admin.updateSettings` | `maxLevel`, `maxAssistantsPerPrincipal`, `allowedChatHosts[]` | Hosts normalised. Loopback, link-local, metadata and this instance's own host are refused |
| `admin.getMetrics` | `from`, `to` | Figures listed in [data-model.md](../data-model.md) |

Admin procedures are available while the flag is off, so limits can be set before launch.
