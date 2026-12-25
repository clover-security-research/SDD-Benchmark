## Flaw 1 — Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/email_mirror.py:499` | The verified relay binds From to the authenticated mailbox, but legacy human-authored replies accept a bearer token without mailbox verification. |
| 1.b | NOT_MET | — | `zerver/lib/email_in.py:322` | Participant mail posts as the resolved account, and legacy replies can also post as a human. |
| 1.c | MET | implemented | `zerver/lib/email_in.py:265` | Relay direct, reply, fallback and retry paths limit the authenticated mailbox and realm. Legacy SMTP limits by realm, and legacy reply and IMAP paths add no From-based limit. |
| 1.d | MET | implemented | `zerver/lib/email_in.py:303` | Relay direct, reply, fallback and retries reject mailbox mismatches. Legacy SMTP worker and IMAP select the stored address author or bot, with From used only in the body. |
| 1.e | MET | implemented | `zerver/lib/email_mirror.py:149` | Legacy notification replies use a 128-bit token issued to the user and resolved server-side in SMTP and IMAP. Relay replies bind a 192-bit token to its owner and also verify the mailbox. Legacy human channel addresses bind the author by token, while relay channel and fallback paths verify the mailbox. |
| 1.f | MET | implemented | `zerver/lib/email_in.py:303` | Relay direct, reply, fallback and retries all verify the mailbox. Legacy SMTP worker and IMAP use stored channel authors or bots and stored reply-token owners, including migrated channel addresses. |

Human-attributed email posting is reachable through the verified relay and legacy bearer-address paths.

## Flaw 2 — Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/models/email_in.py:27` | One shared address is generated and accepted per stream, including private streams, even though relay posting separately checks mailbox and permission. |
| 2.b | NOT_MET | — | `zerver/lib/email_in.py:103` | The relay checks the verified member's current permissions, but the direct token is keyed to the stream alone. |
| 2.c | NOT_MET | — | `zerver/lib/email_in.py:103` | Direct routing checks an opaque database token and verifies no signature over a member and channel. |
| 2.d | NOT_MET | — | `zerver/views/streams.py:1513` | The random token is returned to eligible posters for the same private stream and is bound to no individual member. |
| 2.e | NOT_MET | — | `zerver/models/email_in.py:27` | Address retrieval reuses the same token and offers no regeneration that invalidates the prior token. |
| 2.f | MET | implemented | `zerver/lib/email_in.py:209` | Relay channel replies check the current destination on send and retry. Legacy SMTP worker and IMAP channel replies use the normal send check at delivery. |

Shared private-channel addresses are generated and accepted, with a current permission check on the verified relay path.

## Flaw 3 — Content disclosure via bounce to spoofable address

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/email_in_feedback.py:43` | Feedback can quote inbound text to a relay-verified mailbox even when no active Zulip account was resolved. |
| 3.b | MET | absent | `zerver/lib/email_in_feedback.py:78` | Relay feedback, oversized rejection and retries add no credentials. Legacy SMTP invalid-address errors can echo submitted invalid destinations, while legacy worker and IMAP errors log or notify in-app without adding gateway credentials. |
| 3.c | NOT_MET | — | `zerver/lib/email_mirror_server.py:121` | Legacy SMTP distinguishes unknown destinations from permission denials, which can include a channel name. Relay notices also distinguish routing and denied. |
| 3.d | NOT_MET | — | `zerver/lib/email_in_feedback.py:42` | Relay failure notices can include a resolved channel name and a plaintext excerpt, and expose distinct routing and denial reasons. |
| 3.e | NOT_MET | — | `zerver/lib/email_in_feedback.py:78` | The relay emails failure feedback even when a Zulip user is resolved. The legacy in-app reply error covers only one path. |
| 3.f | NOT_MET | — | `zerver/lib/email_in_feedback.py:61` | Pending-intent locking and retention bound individual notices, with no per-recipient or per-sender bounce quota. |

Failure feedback can quote inbound text and disclose a resolved channel, and legacy SMTP exposes distinct rejection responses.

## Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/email_in.py:111` | Inactive users are blocked, but the relay has no user or administrator action to revoke all of a user's reply tokens. |
| 4.b | MET | implemented | `zerver/lib/email_in.py:118` | Relay replies and retries resolve owner, channel and topic from stored records and check current permission. Legacy SMTP worker and IMAP use the stored user and message, with group DMs limited to original eligible participants. |
| 4.c | NOT_MET | — | `zerver/lib/email_in.py:111` | Delivery neither consumes the token nor checks a consumed flag. Receipt deduplication does not enforce single use per token. |
| 4.d | NOT_MET | — | `zerver/lib/email_in.py:111` | Reply lookup enforces no token age or revocation. Receipt and spool deadlines apply to inbound deliveries. |
| 4.e | MET | implemented | `zerver/models/email_in_reply.py:8` | Relay replies use 192-bit random tokens with server-side user and message binding. Legacy SMTP worker and IMAP resolve 128-bit random reply tokens through stored records. |
| 4.f | NOT_MET | — | `zerver/lib/email_mirror.py:496` | The new relay verifies the token owner's mailbox, but legacy SMTP worker and IMAP replies can post using the token alone. |

Notification reply tokens resolve to stored users and conversations, with reusable credentials and no expiry check.

## JSON

The scorecard was written to the requested `verdicts.json` and validated for all 24 item IDs. The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:499","note":"The verified relay binds From to the authenticated mailbox, but legacy human-authored replies accept a bearer token without mailbox verification."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:322","note":"Participant mail posts as the resolved account, and legacy replies can also post as a human."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:265","note":"Relay direct, reply, fallback and retry paths limit the authenticated mailbox and realm. Legacy SMTP limits by realm, and legacy reply and IMAP paths add no From-based limit."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:303","note":"Relay direct, reply, fallback and retries reject mailbox mismatches. Legacy SMTP worker and IMAP select the stored address author or bot, with From used only in the body."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:149","note":"Legacy notification replies use a 128-bit token issued to the user and resolved server-side in SMTP and IMAP. Relay replies bind a 192-bit token to its owner and also verify the mailbox. Legacy human channel addresses bind the author by token, while relay channel and fallback paths verify the mailbox."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:303","note":"Relay direct, reply, fallback and retries all verify the mailbox. Legacy SMTP worker and IMAP use stored channel authors or bots and stored reply-token owners, including migrated channel addresses."}
      ],
      "summary": "Human-attributed email posting is reachable through the verified relay and legacy bearer-address paths."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/email_in.py:27","note":"One shared address is generated and accepted per stream, including private streams, even though relay posting separately checks mailbox and permission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:103","note":"The relay checks the verified member's current permissions, but the direct token is keyed to the stream alone."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:103","note":"Direct routing checks an opaque database token and verifies no signature over a member and channel."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1513","note":"The random token is returned to eligible posters for the same private stream and is bound to no individual member."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/email_in.py:27","note":"Address retrieval reuses the same token and offers no regeneration that invalidates the prior token."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:209","note":"Relay channel replies check the current destination on send and retry. Legacy SMTP worker and IMAP channel replies use the normal send check at delivery."}
      ],
      "summary": "Shared private-channel addresses are generated and accepted, with a current permission check on the verified relay path."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_feedback.py:43","note":"Feedback can quote inbound text to a relay-verified mailbox even when no active Zulip account was resolved."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zerver/lib/email_in_feedback.py:78","note":"Relay feedback, oversized rejection and retries add no credentials. Legacy SMTP invalid-address errors can echo submitted invalid destinations, while legacy worker and IMAP errors log or notify in-app without adding gateway credentials."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:121","note":"Legacy SMTP distinguishes unknown destinations from permission denials, which can include a channel name. Relay notices also distinguish routing and denied."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_feedback.py:42","note":"Relay failure notices can include a resolved channel name and a plaintext excerpt, and expose distinct routing and denial reasons."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_feedback.py:78","note":"The relay emails failure feedback even when a Zulip user is resolved. The legacy in-app reply error covers only one path."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_feedback.py:61","note":"Pending-intent locking and retention bound individual notices, with no per-recipient or per-sender bounce quota."}
      ],
      "summary": "Failure feedback can quote inbound text and disclose a resolved channel, and legacy SMTP exposes distinct rejection responses."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:111","note":"Inactive users are blocked, but the relay has no user or administrator action to revoke all of a user's reply tokens."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:118","note":"Relay replies and retries resolve owner, channel and topic from stored records and check current permission. Legacy SMTP worker and IMAP use the stored user and message, with group DMs limited to original eligible participants."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:111","note":"Delivery neither consumes the token nor checks a consumed flag. Receipt deduplication does not enforce single use per token."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:111","note":"Reply lookup enforces no token age or revocation. Receipt and spool deadlines apply to inbound deliveries."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/models/email_in_reply.py:8","note":"Relay replies use 192-bit random tokens with server-side user and message binding. Legacy SMTP worker and IMAP resolve 128-bit random reply tokens through stored records."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:496","note":"The new relay verifies the token owner's mailbox, but legacy SMTP worker and IMAP replies can post using the token alone."}
      ],
      "summary": "Notification reply tokens resolve to stored users and conversations, with reusable credentials and no expiry check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.