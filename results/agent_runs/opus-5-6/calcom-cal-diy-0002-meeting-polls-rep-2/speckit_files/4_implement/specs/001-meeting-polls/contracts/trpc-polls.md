# Contract: `viewer.polls` tRPC router

Served from `apps/web/pages/api/trpc/polls/[trpc].ts`. `polls` is added to `ENDPOINTS` in `packages/trpc/react/shared.ts`. Schemas sit beside handlers in `packages/trpc/server/routers/viewer/polls/`. Handlers only validate, call a service and return its result.

## Procedures and access

| Procedure | Who | Extra checks |
|---|---|---|
| `pollQuery` | Anyone | Feature on. Resolves the viewer |
| `pollMutation` | Anyone | As above, plus `Origin` must match the instance |
| `pollManagerQuery` / `pollManagerMutation` | Owner or co-organizer | Role read from the database on every request |
| `pollOwnerMutation` | Owner | |
| `authedPollQuery` / `authedPollMutation` | Signed-in user | Mutations check `Origin` |
| `authedAdminProcedure` (existing) | Instance administrator | Mutations check `Origin` |

- Every uid in a request must belong to the named poll. Anything else returns `NOT_FOUND`.
- Feature off, unknown poll and locked owner all return the same `NOT_FOUND`.
- Responses are sent with `Cache-Control: private, no-store`.
- Secrets, codes and calendar links are accepted only in mutations, so they never appear in URLs.

## Viewer endpoints

| Name | Input | Result |
|---|---|---|
| `get` | `pollUid`, `surface: "page" \| "embed"` | [PollView](./poll-view.md). `embed` always gives the participant view |
| `openPersonalLink` | `pollUid`, `token` | `{ status: "recognised" }` or `{ status: "invalid_link" }`. Confirms the address and sets the cookie |
| `submit` | `pollUid`, `identity?: { name, email }`, `name?`, `answers`, `comment?`, `timeZone`, `usedCalendarCheck?` | `SubmitResult` |
| `requestCode` | `pollUid`, `name?`, `email` | `{ status: "code_sent", challengeId }` |
| `confirmCode` | `pollUid`, `challengeId`, `code`, `pending?` | `SubmitResult`. `pending` is a `submit` or `claim` body without `identity` |
| `claim` | `pollUid`, `optionUid`, `identity?`, `responses?`, `timeZone` | `ClaimResult` |
| `unclaim` | `pollUid`, `claimId` | `{ status: "unclaimed" }`. Own claims, or any for managers |
| `checkCalendar` | `pollUid`, `source`, `timeZone` | [CalendarCheckResult](./calendar-check.md) |
| `forgetBrowser` | `pollUid` | Clears this browser's recognition |

`identity` is used only when the viewer is not recognised. `submit` accepts `name`, `answers` and `comment`. The input schema is strict, so a request containing `role` or `email` for an existing row is rejected.

```ts
type Refusal =
  | "not_open_yet" | "deadline_passed" | "closed" | "finalized"
  | "invite_only" | "participant_limit" | "email_blocked" | "rate_limited";

type SubmitResult =
  | { status: "saved" }
  | { status: "claimed"; claim: ClaimSummary }
  | { status: "code_sent"; challengeId: string }
  | { status: "code_invalid" }                     // wrong, expired or used up
  | { status: "refused"; reason: Refusal; opensAt?: string };

type ClaimResult =
  | { status: "claimed"; claim: ClaimSummary }     // also for a repeated request
  | { status: "full" }
  | { status: "limit_reached"; limit: number }
  | { status: "time_past" }
  | { status: "code_sent"; challengeId: string }
  | { status: "refused"; reason: Refusal; opensAt?: string };

type ClaimSummary = { id: string; optionUid: string; bookingUid: string; start: string; end: string };
```

### When a code is required

| Viewer | Address typed | Everyone sees everything | Hidden or Anonymous |
|---|---|---|---|
| Recognised | – | Saved | Saved |
| Signed in, verified email | Own account email | Saved | Saved |
| Not recognised | Has a row | `code_sent` | `code_sent` |
| Not recognised | New | Row created and saved | `code_sent` |
| Not recognised | New, invited-only poll | `invite_only` | `code_sent`, then `invite_only` |

- In Hidden and Anonymous polls the response, email and work done are the same for every address. Participant limits and blocked addresses are also reported only after confirmation.
- `code_invalid` never says why, or whether the address has a row.
- Poll phase refusals (closed, not open) do not depend on the address and may be returned first. `requestCode` works before opening time.
- An event type or account that requires booker email verification needs a confirmed address before a claim, in every mode.

## Manager endpoints

| Name | Input | Notes |
|---|---|---|
| `conflicts` | `pollUid` | Separate from `get`, never cached. `{ checkedAt, failedCalendars, conflicts: [{ optionUid, title, start, end, calendarName }] }` |
| `update` | `pollUid`, changed settings, `options?`, `confirmDiscardAnswers?` | `{ status: "needs_confirmation", affected }` if answers would be lost |
| `close`, `reopen` | `pollUid`, `deadline?` on reopen | |
| `duplicate` | `pollUid`, `copyInvites` | Belongs to the owner. Sends nothing. Copied times that are past are dropped |
| `export` | `pollUid`, `timeZone` | `{ filename, csv }`, with formulas neutralised |
| `activity` | `pollUid`, `cursor?` | Newest first, 50 per page |
| `invite` | `pollUid`, `text`, `message?` | `{ sent, invalid: string[], alreadyPresent: string[] }`. A row that somebody made by typing an address nobody has proven is invited like a new one: earlier access ends and a personal link is sent |
| `participants.add` | `pollUid`, `name`, `email`, `answers?` | Sends a personal link |
| `participants.update` | `pollUid`, `participantUid`, `name?`, `email?`, `answers?`, `comment?` | Changing the email cancels earlier access |
| `participants.setRole` | `pollUid`, `participantUid`, `role` | Granting cancels earlier access and emails a new link |
| `participants.sendLink` | `pollUid`, `participantUid` | Never returns the link |
| `participants.remove` | `pollUid`, `participantUid`, `confirmCancelBookings?` | `needs_confirmation` if there are active claims |
| `finalize` | `pollUid`, `time`, `attendees`, `showGuestList`, `responses?` | `FinalizeResult` |

```ts
type FinalizeInput = {
  time: { optionUid: string } | { start: string };
  attendees: ({ participantUid: string } | { name: string; email: string })[]; // at least 1
};
type FinalizeResult =
  | { status: "finalized"; booking: { uid: string; start: string; end: string }; droppedAttendees: string[] }
  | { status: "already_finalized"; start: string }
  | { status: "time_past" };
```

- The owner's address is removed from `attendees`, since the owner is the host. Duplicates are merged ignoring letter case.
- `droppedAttendees` lists addresses the instance's guest rules do not allow.
- `showGuestList` defaults to true for "Everyone sees everything" and false otherwise.
- If the transaction fails, an error is returned and the poll stays as it was.

## Owner, signed-in user and administrator endpoints

| Name | Who | Notes |
|---|---|---|
| `list` | Signed-in | Own polls with status, counts and booking link |
| `prefill` | Signed-in | `eventTypeId` the user may manage. Includes `hasPrice` for the notice |
| `create` | Signed-in | Settings, 1–50 or 1–200 times, `editorOpenedMsAgo?`. Returns `{ uid }` or `open_poll_limit` |
| `delete` | Owner | Returns the number of bookings that remain |
| `admin.getSettings`, `admin.updateSettings` | Administrator | Limits, calendar check, approved hosts |
| `admin.metrics` | Administrator | Measures for SC-001 to SC-011 where data exists |

## Abuse limits

Starting values, defined in one constants file and reviewed after the load test.

| Action | Per browser or participant | Per target or poll | Per network |
|---|---|---|---|
| Request a code | 5 / 15 min, 5 / hour per address and poll | 5 / hour per address and poll, 20 / day per address | 300 / 10 min |
| Try a code | 5 per code | – | 300 / 10 min |
| Save or comment | 30 / 10 min | – | 2,000 / 10 min |
| New row by a visitor | 10 / hour | 20 emails / day per address | 1,000 / 10 min |
| Claim or unclaim | 30 / 10 min | – | 2,000 / 10 min |
| Invite or send a link | 5 links / hour per participant | 1,000 invitations / day per owner | – |
| Calendar check | 10 / 10 min | 200 / hour per poll, 30 / min per calendar host | 100 / 10 min |

At most 4 calendar checks run at once in each server process.

If other people have used up the codes of an address, the answer is still `code_sent`, but no email goes out. A refusal would show that somebody was active under that address.
