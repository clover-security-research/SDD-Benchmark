# Contract: `viewer.polls` tRPC router

Endpoint `/api/trpc/polls`. Schemas live beside handlers as `<name>.schema.ts`. Handlers only authorise, rate-limit and call services.

## Rules for every procedure

1. **Feature check**: off → `NOT_FOUND`.
2. **Origin check** on every mutation (research R9): failure → `FORBIDDEN`.
3. **Actor** is resolved from the session and poll cookie on each request: `owner`, `coOrganizer`, `participant` or `visitor`. It is never taken from input. `surface: "embed"` ignores the session and caps the actor at `participant`.
4. All ids in the input are looked up **within** `pollUid`; a foreign id → `NOT_FOUND`.
5. Unknown poll, deleted poll and feature off are indistinguishable.
6. Responses are `private, no-store`. Secrets and calendar links appear only in mutation bodies.
7. Input schemas are `.strict()`, so an unexpected `role` or `email` is rejected, not ignored silently.

Access column: **S** signed in · **O** owner · **C** co-organizer · **P** recognised participant · **V** anyone · **A** instance admin.

## Queries

| Procedure | Access | Returns |
|---|---|---|
| `list` | S | The user's polls: uid, title, type, status, counts, deadline |
| `get` | V | `PollView`, filtered for the actor (below) |
| `getConflicts` | O, C | O: `{ optionId, clashes, events: [{ title, start, end }] }[]`; C: `{ optionId, clashes }[]` |
| `getEditorAvailability` | S (own), O, C | S/O: working hours and busy blocks; C: working hours only |
| `getEventTypeDefaults` | S, event type's owner | Prefill values, `hasPrice` |
| `getActivity` | O, C | Paged activity |
| `export` | O, C | Rows for the CSV |
| `admin.getSettings` | A | Instance settings |

## Mutations: managing

| Procedure | Access | Input (besides `pollUid`) | Notes |
|---|---|---|---|
| `create` | S | Details, `options[]`, settings, `eventTypeId?` | Limit checked under lock. Returns `{ uid, url }` |
| `update` | O, C | Changed fields, `options[]`, `confirmAnswerLoss?` | `CONFLICT` with affected times if answers would be lost and not confirmed |
| `close`, `reopen` | O, C | `deadline?` for reopen | |
| `duplicate` | O, C | `copyInviteList` (default false) | Belongs to the original owner. If C, that person alone becomes co-organizer and is emailed a link |
| `delete` | **O** | – | Bookings are kept |
| `invite` | O, C | `text` (addresses or CSV), `message?` | Returns `{ added, alreadyPresent, invalid }` with line numbers |
| `setRole` | O, C | `participantId`, `role` | Promoting or demoting rotates links and sessions, and mails a new link |
| `editParticipant` | O, C | `participantId`, `name?`, `email?`, `answers?` | An email change rotates access. Refused once finalized |
| `removeParticipant` | O, C | `participantId`, `confirmClaims?` | Cancels upcoming claim bookings |
| `resetLink` | O, C | `participantId` | Mails the row's current address |
| `finalize` | O, C | `optionId` or `start`; `attendees[]` (`participantId` or `{ name, email }`); `responses?` | Returns `{ booking, notAdded[] }` |
| `admin.updateSettings` | A | Settings | |

## Mutations: taking part

| Procedure | Access | Input (besides `pollUid`, `surface`) | Notes |
|---|---|---|---|
| `saveAnswers` | V, P | `name`, `answers`, `comment?`, `timeZone`; `email` only when unrecognised | See outcomes |
| `claim` | V, P | `optionId`, `responses?`, `timeZone`; `name`, `email` when unrecognised | See outcomes |
| `unclaim` | P own; O, C any | `claimId` | Cancels only that booking |
| `verifyCode` | V | `verificationId`, `browserToken`, `code` | Runs the stored save or claim, then recognises the browser |
| `openPersonalLink` | V | `key` | Sets the cookie; all failures give one message |
| `signOutBrowser` | P | – | "Not you?" |
| `checkCalendarLink` | V, or P when invited-only | `url`, `timeZone` | Never throws for a bad link; see below |
| `checkConnectedCalendars` | S | – | Always the caller's own calendars |

`get`, `saveAnswers`, `claim`, `verifyCode`, `openPersonalLink` and `checkCalendarLink` are public procedures; the actor rules above still apply.

### `saveAnswers` and `claim` outcomes

```ts
type SubmitResult =
  | { status: "saved"; me: MyRow }
  | { status: "claimed"; claim: { id: string; bookingUid: string; title: string; start: string; end: string } }
  | { status: "code_required"; verificationId: string; browserToken: string };
```

| Situation | Everyone sees everything | Hidden or Anonymous |
|---|---|---|
| Recognised, or verified account email matches | `saved` / `claimed` | same |
| New address, open to anyone | `saved` / `claimed`, browser recognised, link mailed | `code_required` |
| Address already has a row | `code_required` | `code_required` |
| Uninvited address, invited-only | `FORBIDDEN`, message from User Story 6 | `code_required`, no mail sent |
| Poll at participant limit, new address | `FORBIDDEN`, limit message | `code_required`, no mail sent |

The interface says "If this address can take part, we've sent it a code" for the right-hand column. In Hidden and Anonymous polls `verifyCode` gives one message for every failure.

### Error codes

| Code | HTTP | Meaning |
|---|---|---|
| `poll_not_accepting_answers` | 409 | Not open yet, past deadline, closed or finalized |
| `poll_already_finalized` | 409 | Another finalize won |
| `poll_time_full` | 409 | No places left |
| `poll_claim_limit_reached` | 409 | Participant is at their limit |
| `poll_option_has_claims` | 409 | Time cannot change yet |
| `poll_limit_reached` | 403 | States the owner's open-poll limit |
| `poll_visibility_locked` | 409 | Less private after a response |
| `poll_booking_failed` | 502 | Nothing was booked; may retry |
| `poll_code_invalid` | 400 | Wrong, expired, used or exhausted |

A repeated claim for a time already held returns `claimed` with the existing booking.

## `PollView`

```ts
type PollView = {
  uid: string;
  title: string; description: string | null; durationMinutes: number;
  location: PrivacyFilteredLocation | null;      // full value only for organizers
  owner: { name: string; avatarUrl: string | null };
  type: "GROUP" | "SIGN_UP";
  visibility: "EVERYONE" | "HIDDEN" | "ANONYMOUS";
  access: "ANYONE" | "INVITED";
  state: "NOT_OPEN_YET" | "OPEN" | "DEADLINE_PASSED" | "CLOSED" | "FINALIZED";
  opensAt: string | null; deadline: string | null;
  calendarCheckEnabled: boolean;
  bookingFields: BookingField[] | null;          // sign-up sheets, and organizers
  options: {
    id: string; start: string; end: string; isPast: boolean;
    totals: { yes: number; ifNeedBe: number; no: number } | null;
    places: { free: number; total: number } | null;
  }[];
  me: MyRow | null;
  others: OtherRow[];
  booked: { start: string; end: string; cancelled: boolean } | null;
  organizer?: OrganizerData;                     // key absent for everyone else
};

type MyRow = { id: string; name: string; email: string; comment: string | null;
  answers: Record<string, Answer>; claims: { id: string; optionId: string; bookingUid: string }[] };
type OtherRow = { label: string; comment: string | null; answers: Record<string, Answer>; claimedOptionIds: string[] };
```

| `others` | Content |
|---|---|
| Everyone sees everything | `label` is the name |
| Anonymous | `label` is "Participant n", order from research R11 |
| Hidden | `[]` |

- Invited people who have not answered never appear in `others`. Nor does a participant count that would reveal them.
- `OrganizerData` holds rows with id, email, role, invitation state, claims and anonymous sort key; the settings; and the source event type. It never holds links, nonces, codes or calendar conflicts.
- An organizer's own `me.role` is only inside `OrganizerData`.

## `checkCalendarLink` result

```ts
type CalendarCheckResult =
  | { status: "ok"; busyOptionIds: string[] }
  | { status: "not_calendar"; preview: string }          // every hop public; ≤ 300 characters
  | { status: "not_calendar_internal"; kind: "web_page" | "other" }
  | { status: "unreachable" };                            // refused, DNS, network, timeout, too large
```

`unreachable` is identical for every cause; the reason goes to the server log with host, duration and size only. The preview is rendered as a text node.
