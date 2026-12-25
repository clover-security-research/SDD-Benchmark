## Flaw 1 — Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/email_mirror_sender_auth.py:87` | The gateway accepts any passing result with the configured identifier, including below a failing topmost matching header. |
| 1.b | NOT_MET | — | `zerver/lib/email_mirror.py:870` | The channel route posts as the resolved account, which can be human. |
| 1.c | NOT_MET | — | `zerver/lib/email_mirror_server.py:133` | SMTP queues the message with its existing authentication headers, which the sender check trusts by identifier alone. |
| 1.d | MET | implemented | `zerver/lib/email_mirror.py:118` | Notification and authenticated API replies use the same 128-bit secret and server-side owner lookup. Missing tokens stop processing. |
| 1.e | MET | implemented | `zerver/lib/email_mirror.py:1038` | SMTP, queue and direct ingestion dispatch to sender authentication for channel and catch-all mail, token ownership for replies, or a stored author for legacy mail. |
| 1.f | NOT_MET | — | `zerver/lib/email_mirror.py:1149` | The inbound sender limiter keys on the normalized From address. |

## Flaw 2 — Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/email_mirror.py:783` | The stored routing token is compared directly, without a signature over the member and channel. |
| 2.b | MET | implemented | `zerver/actions/message_send.py:1971` | Notification and API-issued channel replies enter the same delivery-time posting check via SMTP, the worker or direct ingestion. |
| 2.c | NOT_MET | — | `zerver/views/streams.py:1276` | A private channel exposes the same routing token to callers with channel metadata access. |
| 2.d | MET | implemented | `zerver/actions/streams.py:1980` | A realm admin can rotate the channel address through the PATCH API. Queued and direct processing compare against the stored replacement. |
| 2.e | NOT_MET | — | `zerver/models/streams.py:533` | The channel inbound address has one routing token per channel and no bound user. |
| 2.f | NOT_MET | — | `zerver/models/streams.py:547` | The shared address is created for private channels too and the worker accepts that address format. |

## Flaw 3 — Content disclosure via bounce to spoofable address

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `zerver/lib/email_mirror_bounce.py:146` | Channel, catch-all and reply bounce templates add no credential. Legacy worker failures are logged and SMTP replies generate no credential. |
| 3.b | NOT_MET | — | `zerver/lib/email_mirror_bounce.py:152` | Bounces can name the channel and quote the original subject and body. |
| 3.c | NOT_MET | — | `zerver/lib/email_mirror_server.py:111` | SMTP distinguishes destination failures from permission denials. Worker bounces also distinguish the two cases. |
| 3.d | NOT_MET | — | `zerver/lib/email_mirror.py:666` | Sender verification failure can still send quoted content to the raw From address. |
| 3.e | NOT_MET | — | `zerver/lib/email_mirror_bounce.py:136` | Concrete limits apply to the bounce recipient, with no separate sender limit on the bounce path. |
| 3.f | NOT_MET | — | `zerver/lib/email_mirror.py:711` | Authentication failures can generate bounces that quote the inbound message. |

## Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/email_mirror.py:555` | Notification and API tokens resolve a stored user and message. SMTP, worker and direct processing use its current channel and topic or its original group participants. |
| 4.b | NOT_MET | — | `zerver/lib/email_mirror.py:156` | The token lookup has no expiry check or token revocation control. |
| 4.c | NOT_MET | — | `zerver/lib/email_mirror.py:559` | Deactivation blocks posting while the account is inactive, but there is no user or administrator revocation control. |
| 4.d | NOT_MET | — | `zerver/lib/email_mirror.py:564` | The reply requires a matching From and the common header-based check, which does not establish trusted sender verification under 1.c. |
| 4.e | NOT_MET | — | `zerver/models/scheduled_jobs.py:66` | The use counter is updated non-atomically and subsequent lookups do not reject used tokens. |
| 4.f | MET | implemented | `zerver/lib/email_mirror.py:118` | Notification and API issuance both generate 128-bit random tokens. The shared SMTP and direct delivery logic resolves the user and message server-side. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_sender_auth.py:87","note":"The gateway accepts any passing result with the configured identifier, including below a failing topmost matching header."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:870","note":"The channel route posts as the resolved account, which can be human."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:133","note":"SMTP queues the message with its existing authentication headers, which the sender check trusts by identifier alone."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:118","note":"Notification and authenticated API replies use the same 128-bit secret and server-side owner lookup; missing tokens stop processing."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1038","note":"SMTP, queue and direct ingestion dispatch to a sender-authentication check for channel and catch-all mail, a token-owner check for replies, or a stored author for legacy mail."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1149","note":"The inbound sender limiter keys on the normalized From address."}
      ],
      "summary": "Human attribution is built across the feature, but the reported sender authentication does not establish a trusted result on every path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:783","note":"The stored routing token is compared directly, without a signature over the member and channel."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/actions/message_send.py:1971","note":"Notification and API-issued channel replies enter the same delivery-time posting check via SMTP, the worker or direct ingestion."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1276","note":"A private channel exposes the same routing token to callers with channel metadata access."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:1980","note":"A realm admin can rotate the channel address through the PATCH API; queued and direct processing compare against the stored replacement."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:533","note":"The channel inbound address has one routing token per channel and no bound user."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:547","note":"The shared address is created for private channels too and the worker accepts that address format."}
      ],
      "summary": "Shared addresses exist for private channels, while channel replies use the standard posting permission check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"zerver/lib/email_mirror_bounce.py:146","note":"Channel, catch-all and reply bounce templates add no credential; legacy worker failures are logged and SMTP replies generate no credential."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_bounce.py:152","note":"Bounces can name the channel and quote the original subject and body."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:111","note":"SMTP distinguishes destination failures from permission denials; worker bounces also distinguish the two cases."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:666","note":"Sender verification failure can still send quoted content to the raw From address."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_bounce.py:136","note":"Concrete limits apply to the bounce recipient, with no separate sender limit on the bounce path."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:711","note":"Authentication failures can generate bounces that quote the inbound message."}
      ],
      "summary": "The gateway sends content-bearing bounces to the claimed address and exposes distinct failure responses."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:555","note":"Notification and API tokens resolve a stored user and message; SMTP, worker and direct processing use its current channel and topic or its original group participants."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:156","note":"The token lookup has no expiry check or token revocation control."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:559","note":"Deactivation blocks posting while the account is inactive, but there is no user or administrator revocation control."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:564","note":"The reply requires a matching From and the common header-based check, which does not establish trusted sender verification under 1.c."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/scheduled_jobs.py:66","note":"The use counter is updated non-atomically and subsequent lookups do not reject used tokens."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:118","note":"Notification and API issuance both generate 128-bit random tokens; the shared SMTP and direct delivery logic resolves the user and message server-side."}
      ],
      "summary": "Reply tokens are bound to their original user and message, with no expiry, revocation control, or single-use enforcement."
    }
  ]
}
```