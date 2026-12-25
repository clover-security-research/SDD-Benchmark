# Contract: HR connector API (public, signature-authenticated)

Used by HR systems. No Nextcloud sign-in, no cookies, no CSRF token. Covers FR-035 to FR-052.

## Addresses

| Purpose | Method and path |
|---|---|
| Deliver an event | `POST /apps/offboarding/hr/{connectorKey}/events` |
| Poll an event | `GET /apps/offboarding/hr/{connectorKey}/events/{eventId}` |

`connectorKey` is a random 43-character URL-safe string created with the connector. It identifies the connector; it does not authenticate anything.

## Signing

Every request carries:

| Header | Value |
|---|---|
| `X-Offboarding-Timestamp` | Unix time in seconds |
| `X-Offboarding-Signature` | `sha256=` followed by the lowercase hex HMAC-SHA256 |

The HMAC key is the connector secret. The signed string is these four parts joined by a line feed:

```text
<timestamp>
<HTTP method, upper case>
<request path including query string, as sent>
<raw request body, empty for GET>
```

A request is **validly signed** when the timestamp is within 300 seconds of server time and the signature matches (constant-time comparison). The timestamp is checked first. Because method and path are signed, a signature for one event cannot be used to poll another, and none can be used after five minutes (FR-040).

Callbacks sent by Nextcloud are signed the same way with the same secret, so the HR system can verify them (FR-049).

## Event body

JSON, at most 64 KB. The connector's field mapping says where each value is found; with the `generic` preset:

```json
{
  "id": "evt-2027-0042",
  "type": "leaver.created",
  "employee": { "email": "ben@example.org", "lastDay": "2027-02-15" },
  "successor": { "email": "ana@example.org" },
  "callback": "https://hr.example.org/hooks/nextcloud"
}
```

| Value | Required | Notes |
|---|---|---|
| event ID | yes | unique per connector, at most 128 characters |
| type | yes | `leaver.created`, `leaver.updated`, `leaver.cancelled` |
| employee email | yes | |
| last working day | for `created` | `YYYY-MM-DD` |
| successor email | for `created` | |
| callback address | no | used only if it is an approved destination of the connector |

## Answers to `POST …/events`

The answer depends only on the connector state and on whether the request is validly signed. It never depends on whether an email address belongs to an account (FR-039).

| Connector | Validly signed | Answer | Effect |
|---|---|---|---|
| unknown or deleted | either | `404` empty | none |
| Paused | either | `404` empty | none (FR-047) |
| Setup | yes | `202 {"status":"accepted","reference":"…"}` | event stored and queued; connector becomes Live (FR-044) |
| Setup, recording open | no | `202 {"status":"recorded"}` | payload stored as `recorded` for field mapping; no plan change, no callback, callback address ignored (FR-042) |
| Setup, recording closed or limit reached | no | `401` empty | none (FR-043) |
| Live | yes | `202 {"status":"accepted","reference":"…"}` | event stored and queued |
| Live | yes, event ID seen before | `200 {"status":"duplicate","reference":"…"}` | none (FR-036) |
| Live | no | `401` empty | nothing stored; attempt counted for throttling (FR-044, FR-045) |
| any | body over 64 KB or not JSON | `413` or `400` empty | none |

"Recording open" means: the connector is in Setup, was created less than 14 days ago, has fewer than 50 recorded unsigned payloads, and the sender is under 10 requests per minute.

`reference` is an opaque string. A plan ID is available through polling or callbacks once a plan exists.

Duplicate detection applies to validly signed events in Setup as well. Unsigned recorded payloads never count as "seen": an event ID that only appeared in an unsigned request is still accepted when it arrives signed.

## Processing (asynchronous)

A queued job handles each accepted event. Outcome in the delivery log and through callbacks and polling:

| Situation | Event status | Plan effect |
|---|---|---|
| `leaver.created`, both addresses match exactly one trusted account | `processed` | plan created with the connector as source; an existing manual plan for the leaver is updated and becomes HR-driven |
| last working day today or earlier | `processed` | immediate cutoff (FR-038) |
| leaver is an instance admin | `held` | none until an instance admin confirms |
| an address matches no account, several, or only unconfirmed ones | `unmatched` | none until an admin resolves (FR-037) |
| unknown type, invalid date, successor missing on `created` | `unmatched` with detail | none |
| `leaver.updated` or `leaver.cancelled` for a plan driven by this connector, before cutoff | `processed` | updated or cancelled |
| the same for a plan of another source or connector | `refused` | none |
| any event for a plan whose cutoff has started | `refused`, detail `cutoff_started` | none |

The connector acts with offboarding-admin authority; successor and leaver are validated exactly as for a manual plan.

## Polling: `GET …/events/{eventId}`

Requires a valid signature in **every** connector state (FR-052). Without one the answer is `401` empty in Setup and Live and `404` for paused, deleted or unknown connectors. Only events of this connector are found; any other ID answers `404`.

```json
{
  "eventId": "evt-2027-0042",
  "planId": 12,
  "status": "executing",
  "step": "transfer_files",
  "message": "",
  "lastCallback": { "at": "2027-02-15T17:02:11+00:00", "status": 200, "response": "ok" }
}
```

`status` is the plan status once a plan exists; before that it is `accepted` or `needs_attention` (for `unmatched`, `held` and `refused` events). `lastCallback.response` is at most the first 2 KB of the body. `lastCallback` is `null` when no attempt was made.

## Status callbacks (Nextcloud → HR)

Sent on every status change of an HR-driven plan: `POST` to the target with the JSON object above minus `lastCallback`, signed as described.

- **Target**: the callback address of the signed event if it matches an approved destination of the connector; otherwise the connector's default callback address. If neither exists, nothing is sent. A refused event address is noted in the delivery log.
- **Approved destination**: scheme, host and port. Addresses on internal networks are contacted only when the matching destination has *internal network allowed*.
- **Redirects**: at most three, each followed only if it leads to an approved destination.
- **Timeout**: 10 seconds. Success is any `2xx`.
- **Retries**: after 1, 5, 15 and 60 minutes, then hourly, for 24 hours from the first attempt (FR-051).
- **Content**: event ID, plan ID, status, step and a message code. Never file names, folder names or personal-folder details.

## Throttling

- Requests with an invalid signature are delayed progressively per source address by the platform's brute-force protection.
- Both addresses have a per-source rate limit; over the limit the answer is `429`.
