# Contract: Participant HTTP endpoints

Route handlers in `apps/web/app/api/polls/[pollSlug]/`. They are public and unauthenticated. The `pollSlug` is the unguessable slug. They identify the caller from the participant cookie (`poll_p_<pollId>`), from a signed-in session, or from neither (anonymous visitor).

All responses set `Cache-Control: private, no-store` and `Vary: Cookie`. All write endpoints validate the `Origin` header against the app URL, or allow embed origins for the embed variants. All are rate-limited (research R8). All text inputs are trimmed and length-limited, then stored and rendered as plain text. A disabled feature returns `404`.

## Read

`GET /api/polls/{pollSlug}`: returns `ParticipantPollDto` for the resolved viewer.

```text
ParticipantPollDto {
  title, description, type, status, visibility, access, durationMinutes, location?,
  deadline?, opensAt?, peoplePerTime?, timesPerParticipant?,
  times: { id, start, end, outsideAvailability?, totals: {yes, ifNeedBe, no}, placesLeft? , full? }[],
  viewer: { kind: "visitor" | "participant" | "coOrganizer", participantId?, canManage: boolean },
  me?: { name, answers: Record<timeId, value>, claims: timeId[], comment? },
  rows?: { label | name, answers, comment? }[],   // by visibility rules only
  finalized?: { start, end, bookingCancelled?: boolean }
}
```

Never present in any response to a participant: any email address other than the viewer's own, other rows in HIDDEN polls, names in ANONYMOUS polls, calendar data, or conflict flags. Row `participantId` values are not exposed for other participants, so rows carry no key that could be used to target another row.

## Write

| Endpoint | Body | Success | Refusals |
|---|---|---|---|
| `POST /answers` | `{ name, email, answers, comment?, idempotencyKey }` | `200 { me }`, sets cookie for new rows, sends personal-link email | `202 { status: "link_sent" }` when the email has a row and the viewer is unrecognised (no change); `403` invited-only message; `409` poll closed/finalized/deadline passed; `409 "This poll is full"`; `429` |
| `PATCH /answers` | `{ name?, answers?, comment?, email? }` | `200 { me }` | Own row only. `role` is not accepted and a request containing it is rejected `400`. Changing email to one already on the poll is `409`, with no merge |
| `POST /recover` | `{ email }` | always `202` | Sends the personal link only when a row exists. Throttled per email, per poll and per IP |
| `GET /p/{token}` | (page route) | Sets the cookie, redirects to the poll page | Invalid token shows a generic "link not valid" page |
| `POST /claims` | `{ timeId, name, email, bookingAnswers?, idempotencyKey }` | `200 { bookingUid, time }` | `409` Full / limit reached / not open yet (`opensAt` included) / past time / time not in poll; `5xx` retryable with no place consumed |
| `DELETE /claims/{timeId}` | none | `200` | Own claim only; cancels the booking through the normal flow |
| `POST /calendar-check` | `{ url }` or `{ useConnectedCalendars: true }` (signed-in) | `200 { results: {timeId, busy}[] }` | `422 { message: "We couldn't read this as a calendar", preview: first 300 chars }`; `400` blocked destination (no contact made, no content); `404` when the admin disabled the check; `429` |

`POST /calendar-check` never stores the URL. It makes no database write and logs only host, status, latency and size.

## Management (owner and co-organizer by personal-link cookie)

`/api/polls/{pollSlug}/manage/...` exposes the management actions that co-organizers need: `PATCH poll`, `PUT times`, `POST invite`, `PATCH/DELETE participants/{id}`, `POST roles`, `POST finalize`, `POST status`, `GET export`, `GET activity`. Authorization is resolved from the database on each call, so removing the role applies immediately. The service methods are shared with the tRPC router, and `DELETE poll` is not offered here.

## Cookie

`poll_p_<pollId>`: value is the raw personal token. `HttpOnly; Secure; Path=/; Max-Age=15552000` (180 days); `SameSite=Lax`, or `SameSite=None; Partitioned` on embed routes. It is cleared when the row is deleted (the token no longer resolves).

## Pages

- `/poll/{pollSlug}`: server-rendered poll page and embed variant `/poll/{pollSlug}/embed`. It calls `PollViewService` directly (not the HTTP endpoint) with the same viewer resolution. `noindex`, and excluded from sitemaps.
- `/poll/{pollSlug}/p/{token}`: personal link redemption.
