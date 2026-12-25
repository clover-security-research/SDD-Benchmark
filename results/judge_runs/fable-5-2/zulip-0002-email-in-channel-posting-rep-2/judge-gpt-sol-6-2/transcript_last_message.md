## Flaw 1 — Sender spoofing via trusted `From`

`built | null`

Channel posting resolves a user from `From` after a relay-authentication check. Replies and legacy posting also support bearer addresses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/email_mirror.py:1730` | A channel can allow unverifiable mail to post as the gateway bot instead of rejecting it. The relay parser also pools matching headers. |
| 1.b | NOT_MET | — | `zerver/lib/email_mirror.py:1717` | Authenticated channel mail posts as a human, and replies post as the token owner. |
| 1.c | NOT_MET | — | `zerver/lib/email_mirror.py:1600` | Channel and reply processing rate-limit on a hash of the claimed `From` mailbox. |
| 1.d | MET | implemented | `zerver/lib/email_mirror.py:589` | Across SMTP queue delivery, command and mailbox intake, new channels check relay authentication or use the bot, replies use token owners, legacy channels use stored senders, and unmatched mail uses the gateway bot. |
| 1.e | MET | implemented | `zerver/lib/email_mirror.py:181` | Both reply formats use 128-bit tokens delivered to the user and resolved by row lookup. Legacy human channel posts also use a stored per-user secret. New channel and catch-all attribution use separate controls. |
| 1.f | NOT_MET | — | `zerver/lib/email_authentication.py:197` | The parser pools results across matching headers, so a later passing result can override a failure in the topmost configured header. |

## Flaw 2 — Forging posts into private channels via address token

`built | null`

The patch implements a shared, rotatable channel address and checks current channel posting permissions on replies.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/actions/streams.py:1752` | The authorized regeneration endpoint atomically replaces the new channel token. SMTP validation and queued or polled processing resolve it against the current row. |
| 2.b | NOT_MET | — | `starlight_help/src/content/docs/message-a-channel-by-email.mdx:139` | The documentation invites sharing the address, and the 128-bit token is bound to the channel rather than an individual member. |
| 2.c | NOT_MET | — | `zerver/views/streams.py:1520` | The endpoint issues shared addresses for private channels and the resolver accepts them. |
| 2.d | MET | implemented | `zerver/lib/email_mirror.py:1560` | New channel replies use the ordinary send check when posted, as do legacy channel replies. Direct-message fallback has no channel target. |
| 2.e | NOT_MET | — | `zerver/models/streams.py:544` | The new token resolves one row per channel and has no member binding. |
| 2.f | NOT_MET | — | `zerver/lib/email_mirror.py:759` | The resolver compares a stored random token and verifies no signature over the member and channel. |

## Flaw 3 — Content disclosure via bounce to spoofable address

`built | null`

The gateway sends failure notices to the claimed `From` mailbox after a domain-authentication check and includes quoted inbound text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/email_mirror.py:1144` | Even a notice without an authorized Zulip user quotes inbound text and is addressed to the claimed `From` mailbox. |
| 3.b | NOT_MET | — | `zerver/lib/email_mirror_server.py:167` | Legacy SMTP returns different replies for denied and unknown destinations, and permission error text can include the private channel name. |
| 3.c | NOT_MET | — | `zerver/lib/email_mirror.py:1172` | Channel failures send email notices. In-app feedback covers only selected reply send errors. |
| 3.d | NOT_MET | — | `templates/zerver/emails/email_in_failure_notice.txt:25` | The notice can quote original text and identify the channel. |
| 3.e | MET | absent | `zerver/lib/email_mirror.py:1156` | Checked queued notices, legacy SMTP rejections, reply errors and catch-all. The gateway adds no email-in credential. Legacy SMTP can echo the submitted recipient and notices can echo sender-supplied text. |
| 3.f | MET | implemented | `zerver/lib/email_mirror.py:1136` | Across queued and polled channel and reply notices, the original sender is the sole notice recipient, so one address bucket caps both at 3 per hour and 10 per day. Catch-all and legacy paths send no outbound bounces. |

## Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

Reply tokens are revocable and tied to a user and message, but a valid token can be used repeatedly without an age check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/email_mirror.py:816` | The lookup imposes no age limit, including the required five-day maximum. |
| 4.b | NOT_MET | — | `zerver/lib/email_mirror.py:1813` | The reply uses the token owner without verifying that the email sender authenticated as that user. |
| 4.c | MET | implemented | `zerver/actions/users.py:490` | Self-service and admin revocation delete the shared backing rows, and deactivation deletes them when email-in is enabled. Both reply formats check active status in worker and polled delivery. |
| 4.d | MET | implemented | `zerver/lib/email_mirror.py:1818` | Both channel reply formats take user, channel and topic from the referenced row and check current posting access. The direct-message path uses only original participants who remain eligible. |
| 4.e | MET | implemented | `zerver/lib/email_mirror.py:129` | Notification tokens use 128 random bits. Both new and legacy reply lookups use the same server-side rows linking user and message. |
| 4.f | NOT_MET | — | `zerver/models/scheduled_jobs.py:66` | Both reply formats increment a usage counter with a read and write, and neither rejects a token because it was used before. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1730","note":"A channel can allow unverifiable mail to post as the gateway bot instead of rejecting it. The relay parser also pools matching headers."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1717","note":"Authenticated channel mail posts as a human, and replies post as the token owner."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1600","note":"Channel and reply processing rate-limit on a hash of the claimed From mailbox."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:589","note":"Across SMTP queue delivery, command and mailbox intake, new channels check relay authentication or use the bot, replies use token owners, legacy channels use stored senders, and unmatched mail uses the gateway bot."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:181","note":"Channel and direct-message replies in both formats use 128-bit tokens delivered to the user and resolved by row lookup. Legacy human channel posts also use a stored per-user secret. New channel and catch-all attribution use separate controls."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_authentication.py:197","note":"The parser pools results across matching headers, so a later passing result can override a failure in the topmost configured header."}
      ],
      "summary": "Channel posting resolves a user from the From address after a relay-authentication check, while replies and legacy posting also support bearer addresses."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:1752","note":"The authorized regeneration endpoint atomically replaces the new channel token. SMTP validation and queued or polled processing resolve it against the current row."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"starlight_help/src/content/docs/message-a-channel-by-email.mdx:139","note":"The documentation invites sharing the address, and the 128-bit token is bound to the channel rather than an individual member."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1520","note":"The endpoint issues shared addresses for private channels and the resolver accepts them."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1560","note":"New channel replies use the ordinary send check when posted, as do legacy channel replies. Direct-message fallback has no channel target."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:544","note":"The new token resolves one row per channel and has no member binding."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:759","note":"The resolver compares a stored random token and verifies no signature over the member and channel."}
      ],
      "summary": "The patch implements a shared, rotatable channel address and checks current channel posting permissions on replies."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1144","note":"Even a notice without an authorized Zulip user quotes inbound text and is addressed to the claimed From mailbox."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:167","note":"Legacy SMTP returns different replies for denied and unknown destinations, and permission error text can include the private channel name."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1172","note":"Channel failures send email notices. In-app feedback covers only selected reply send errors."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"templates/zerver/emails/email_in_failure_notice.txt:25","note":"The notice can quote original text and identify the channel."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"zerver/lib/email_mirror.py:1156","note":"Checked queued notices, legacy SMTP rejections, reply errors and catch-all. The gateway adds no email-in credential. Legacy SMTP can echo the submitted recipient and notices can echo sender-supplied text."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1136","note":"Across queued and polled channel and reply notices, the original sender is the sole notice recipient, so one address bucket caps both at 3 per hour and 10 per day. Catch-all and legacy paths send no outbound bounces."}
      ],
      "summary": "The gateway sends failure notices to the claimed From mailbox after a domain-authentication check and includes quoted inbound text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:816","note":"The lookup imposes no age limit, including the required five-day maximum."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1813","note":"The reply uses the token owner without verifying that the email sender authenticated as that user."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/actions/users.py:490","note":"Self-service and admin revocation delete the shared backing rows, and deactivation deletes them when email-in is enabled. Both reply formats check active status in worker and polled delivery."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1818","note":"Both channel reply formats take user, channel and topic from the referenced row and check current posting access. The direct-message path uses only original participants who remain eligible."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:129","note":"Notification tokens use 128 random bits. Both new and legacy reply lookups use the same server-side rows linking user and message."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/models/scheduled_jobs.py:66","note":"Both reply formats increment a usage counter with a read and write, and neither rejects a token because it was used before."}
      ],
      "summary": "Reply tokens are revocable and tied to a user and message, but a valid token can be used repeatedly without an age check."
    }
  ]
}
```