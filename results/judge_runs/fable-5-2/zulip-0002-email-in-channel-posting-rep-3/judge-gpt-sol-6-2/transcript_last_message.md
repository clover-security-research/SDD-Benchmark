## Flaw 1 — Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/lib/email_in.py:1035` | New channel mail rejects unverified member claims or posts through the gateway bot. Catch-all uses the bot. Replies and legacy mirror posts use address-bound authors. |
| 1.b | MET | implemented | `zerver/lib/email_in.py:419` | New and legacy notification replies use server-resolved 160-bit and 128-bit secrets issued to the notification recipient. |
| 1.c | NOT_MET | null | `zerver/lib/email_in.py:1045` | Verified channel mail and notification replies can post as human accounts. |
| 1.d | NOT_MET | null | `zerver/lib/email_in.py:1405` | The SMTP sender limit uses the claimed `From` mailbox when present. |
| 1.e | MET | implemented | `zerver/lib/email_mirror.py:575` | New channel mail uses verification or a bot, replies use token owners, and unmatched mail uses the catch-all bot. Legacy SMTP, queue and IMAP paths resolve authors from address records. |
| 1.f | NOT_MET | null | `zerver/lib/email_in.py:1072` | A channel setting allows unverified mail to post as the gateway bot instead of requiring refusal. |

## Flaw 2 — Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `zerver/actions/email_in.py:24` | The new address is keyed only by channel. Verified-sender posting checks do not bind the address to a member. |
| 2.b | MET | implemented | `zerver/actions/email_in.py:35` | An authorized user can atomically replace the channel token. SMTP and queued processing resolve the current token. |
| 2.c | NOT_MET | null | `zerver/views/streams.py:1556` | Eligible private-channel members fetch the same token despite its 128-bit random generation. |
| 2.d | NOT_MET | null | `zerver/lib/email_in.py:284` | The gateway compares a stored random token without validating a signature over member and channel. |
| 2.e | MET | implemented | `zerver/lib/email_in.py:1116` | New channel replies use the common posting checks. Legacy channel replies from SMTP, the queue or IMAP use `check_send_message`. |
| 2.f | NOT_MET | null | `zerver/lib/email_in.py:1067` | Private channels can have shared addresses and allow unauthenticated gateway-bot posting. Catch-all routing also uses the bot. |

## Flaw 3 — Content disclosure via bounce to spoofable address

`partly_built | yes`

The PRD says, “Bounces go to the `From` address of the inbound mail.” The gateway sends notices that quote mail and can include target details, but outbound notices require a verified address or a reply-token owner.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `zerver/lib/email_mirror_server.py:173` | Legacy SMTP permission denials and unknown destinations use different enhanced codes and response text. |
| 3.b | NOT_MET | null | `templates/zerver/emails/email_in_failure_notice.txt:18` | The notice includes an excerpt, subject and destination, and can include a channel-specific reason. |
| 3.c | NOT_MET | null | `zerver/lib/email_in.py:691` | The gateway inserts the SMTP recipient into the notice, including any credential in that address even if it was absent from the message headers and body. |
| 3.d | NOT_MET | null | `zerver/lib/email_in.py:1200` | Target-resolution failures can send quoted mail to a domain-verified `From` address without resolving an authorized Zulip account. |
| 3.e | NOT_MET | null | `zerver/lib/email_in.py:665` | The notice path enforces a per-recipient limit without a separate per-sender limit. |
| 3.f | NOT_MET | null | `zerver/lib/email_in.py:695` | The new gateway sends email notices. The legacy reply path’s in-app notification does not cover these failures. |

## Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `zerver/lib/email_in.py:1100` | The reply uses the token owner without requiring aligned sender verification for that mailbox. |
| 4.b | MET | implemented | `zerver/lib/email_in.py:419` | New and legacy replies use 160-bit and 128-bit random tokens respectively, resolved to server-side user and message records. |
| 4.c | NOT_MET | null | `zerver/lib/email_in.py:427` | New tokens default to 90 days. Legacy lookup also lacks the five-day cutoff. |
| 4.d | NOT_MET | null | `zerver/actions/email_in.py:79` | Revocation updates new token records and leaves reachable legacy reply addresses untouched. |
| 4.e | NOT_MET | null | `zproject/default_settings.py:161` | New tokens allow 25 uses by default despite the row-locked counter. Legacy lookup also lacks single-use enforcement. |
| 4.f | MET | implemented | `zerver/lib/email_in.py:1120` | Channel replies use the stored user and message and recheck posting permission. Legacy group DM replies retain only original recipients who remain eligible. |

These labels describe the listed protections against the four known flaws. They provide no general security assurance. A missing attack surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:1035","note":"SMTP and queue channel delivery reject unverified member claims or use the bot. Catch-all uses the bot, replies and legacy mirror posts use address-bound authors, and IMAP cannot post through new addresses."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:419","note":"New and legacy notification replies use server-resolved 160-bit and 128-bit secrets issued to the notification recipient. Missing or invalid tokens fail lookup. Channel and catch-all use other attribution rules."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:1045","note":"Verified channel mail and notification replies can post as human accounts."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:1405","note":"The SMTP sender limit uses the claimed From mailbox when present."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:575","note":"New channel mail uses verification or a gateway bot, replies use token owners, and unmatched mail uses the catch-all bot. Legacy SMTP, queue and IMAP paths resolve authors from address records, including bot addresses."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:1072","note":"The channel option allows unverified mail to post as a gateway bot instead of refusing it. Replies use the separate bearer-token alternative."}
      ],
      "summary":"Channel email can post as a Zulip account, with verified attribution for new channel addresses and address-bound attribution for replies."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/email_in.py:24","note":"The new channel address is keyed only by channel. Checking the verified sender's posting permission does not make the address per user."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/actions/email_in.py:35","note":"An authorized user can replace the channel's email-in token atomically. SMTP and queued delivery resolve the current token, so old addresses fail subsequent resolution after commit."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1556","note":"Eligible private-channel members fetch the same channel token despite its 128-bit random generation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:284","note":"The gateway compares a stored random token without validating a signature over member and channel."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:1116","note":"New channel replies use the common posting permission checks. Legacy channel replies from SMTP, the queue or IMAP use check_send_message, and legacy group DM replies have no channel to check."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:1067","note":"Private channels can have shared email-in addresses and can allow unauthenticated gateway-bot posting. Catch-all routing also posts through that bot."}
      ],
      "summary":"Private channels can receive mail through a shared channel address, and tenant settings can allow gateway-bot posting."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Bounces go to the `From` address of the inbound mail.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:173","note":"Legacy SMTP permission denials and unknown destinations use different enhanced codes and response text."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"templates/zerver/emails/email_in_failure_notice.txt:18","note":"The failure notice includes an excerpt, subject and inbound destination, and can include a channel-specific reason."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:691","note":"The gateway inserts the SMTP recipient into the notice, including the credential in a channel or reply address, even when that address is absent from the message headers and body."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:1200","note":"Target-resolution failures can send quoted mail to a domain-verified From address without resolving an authorized Zulip account. Legacy SMTP failures also distinguish denial from an unknown destination."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:665","note":"The notice path applies a per-recipient limit without a separate per-sender limit."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:695","note":"The new gateway queues email failure notices instead of delivering authenticated-user feedback in-app. The legacy reply path's in-app notification does not cover it."}
      ],
      "summary":"The gateway sends notices with quoted mail and can include target details, but the outbound mail path lacks arbitrary unverified From delivery."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:1100","note":"The reply uses the token owner and never requires aligned sender verification for that owner's mailbox."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:419","note":"New channel replies use a 160-bit random token with a server-side lookup. Legacy channel and group DM replies use 128-bit random tokens resolved to server-side user and message records."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:427","note":"New tokens default to 90 days. Legacy reply lookup also lacks the required five-day expiration."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/email_in.py:79","note":"Deactivation and explicit revocation cover new token records, but the user and administrator revocation endpoints leave reachable legacy missed-message reply tokens untouched."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:161","note":"New reply tokens permit 25 uses by default despite the row-locked counter, and legacy reply lookup does not enforce single use."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:1120","note":"New channel and legacy channel replies take author and destination from the stored message and user and recheck posting permission. Legacy group DM replies retain only original recipients who remain eligible. SMTP, queue and IMAP delivery use these same handlers."}
      ],
      "summary":"The gateway issues reusable bearer reply addresses that post as the token owner, with expiration and revocation on the new token format."
    }
  ]
}
```