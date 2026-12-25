# Contract: data delivered to viewers

`PollView` is what `polls.get` and the server-rendered page deliver. It enforces FR-027 to FR-032.

```ts
type PollView =
  | { kind: "participant"; poll: ParticipantPollView }  // visitors, participants, every embed
  | { kind: "manager"; poll: ManagerPollView };
```

## ParticipantPollView

| Field | Notes |
|---|---|
| `uid`, `title`, `description`, `durationMinutes`, `ownerName` | |
| `locationLabel` | General label such as "Google Meet". Never a meeting link |
| `type`, `visibility`, `phase`, `opensAt`, `deadline` | |
| `serverNow` | For the opening countdown |
| `calendarCheck` | `{ available, connectedCalendars }` |
| `bookingFields` | Sign-up sheets only |
| `options[]` | `uid`, `start`, `end`, `isPast`, `totals` (group), `places: { total, free }` (sign-up) |
| `me` | `null` for visitors. Otherwise `uid`, `name`, `email`, `answers`, `comment`, `claims`, `isConfirmed` |
| `others[]` | `key`, `label`, `answers` or `claimedOptionUids`, `comment`. See below |
| `finalized` | `{ start, end, cancelled }`. Attendees also get `bookingUid` and `meetingUrl` |

`others[]` by visibility:

| | Everyone sees everything | Hidden | Anonymous |
|---|---|---|---|
| Rows delivered | All | **Empty array** | Rows with answers, a claim or a comment |
| `key` | `p1`, `p2`… | – | `p1`, `p2`… |
| `label` | Name, or "Invited guest" if none | – | "Participant n" |
| Answers, comment | Yes | – | Yes |

Never delivered in this view: other people's emails, roles, uids or accounts; invited or confirmed state; row times; the invite list or its size; the access setting's invited addresses; "outside availability"; conflicts; activity; manager answers to booking questions; other people's question answers or bookings.

An attendee is a recognised participant with a confirmed address that is on the booking. An unconfirmed row does not receive `bookingUid` or `meetingUrl` for a finalized group poll.

## ManagerPollView

Everything above, plus:

- `isOwner`, `access`, and all settings.
- `participants[]` with `uid`, `name`, `email`, `role`, `isInvited`, `isConfirmed`, `answers`, `comment`, and `claims` with question answers.
- `options[].isOutsideAvailability`.
- `finalized` with booking uid, meeting link, and whether the guest list is hidden.

It never contains personal links, link versions, browser hashes or codes. Conflicts come from `polls.conflicts`.

## Rules for the implementation

1. `projectPollForParticipant(fullData, viewerParticipantUid | null)` is the only way to build a participant view. It is pure and has no server imports.
2. The server parses its result with a strict schema before returning it.
3. "View as participant" runs the same function in the browser with `null`, on data the manager already holds.
4. Page metadata (title, preview image) uses only `title` and `ownerName`.
5. `me` is found from the resolved identity, never from a uid in the request.

## Required test matrix

Each visibility × visitor, unconfirmed participant, confirmed participant, co-organizer, owner × page, embed. Seed every private value with a unique marker string. Check the full HTML, the serialised page data and the tRPC response for markers that viewer must not receive.
