## Flaw 1 · Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/rate_limiter.py:462` | The inbound bucket hashes the normalized MIME `From` value after receipt verification. |
| 1.b | NOT_MET | — | `zerver/actions/email_in_grants.py:65` | The signed adapter verifies the exact mailbox, but an administrator can bind it to a guest with a different account email without the guest registering it. |
| 1.c | MET | implemented | `zerver/worker/email_in.py:39` | Dedicated routes require signed exact-mailbox agreement. Legacy delivery gets the author from the address record. |
| 1.d | NOT_MET | — | `zerver/lib/email_in_routing.py:110` | The signed `From` mailbox selects the account on dedicated routes. The reply token additionally constrains it. |
| 1.e | MET | implemented | `zerver/lib/email_in_adapter.py:21` | Channel, reply and review posts require a signed mailbox. Legacy SMTP, pipe and IMAP use address-bound authors or the configured bot. |
| 1.f | NOT_MET | — | `zerver/actions/email_in_send.py:25` | The posting code uses the resolved human account as the author. |

## Flaw 2 · Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/actions/email_in_send.py:25` | Dedicated replies recheck subscription and run the normal send check. Legacy channel replies run the normal send check for the token owner. |
| 2.b | NOT_MET | — | `zerver/actions/email_in_channels.py:61` | The gateway generates and accepts a shared address for private channels. |
| 2.c | NOT_MET | — | `zerver/actions/email_in_channels.py:61` | The endpoint changes enablement and has no user-specific regeneration operation. |
| 2.d | NOT_MET | — | `zerver/actions/email_in_channels.py:61` | The 128-bit random token is shared across authorized managers and has no member binding. |
| 2.e | NOT_MET | — | `zerver/lib/email_in_routing.py:62` | The router matches a stored channel token. The signed receipt authenticates transport metadata. |
| 2.f | NOT_MET | — | `zerver/lib/email_in_routing.py:62` | The shared channel address resolves no member. The gateway checks the separately resolved sender's permissions. |

## Flaw 3 · Content disclosure via bounce to spoofable address

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/lib/email_in_feedback.py:75` | Worker and reconciliation feedback and SMTP rejections add no gateway-issued credential. |
| 3.b | NOT_MET | — | `zerver/lib/email_in_feedback.py:96` | The new failure path sends email through the feedback provider and has no in-app delivery. |
| 3.c | NOT_MET | — | `zerver/lib/email_in_feedback.py:83` | The renderer can quote the inbound body without resolving an authorized Zulip account. Dispatch uses the normalized mailbox. |
| 3.d | NOT_MET | — | `zerver/worker/email_in.py:56` | Rate-rejected mail can still schedule feedback. Dispatch has no per-recipient or per-sender bounce limit. |
| 3.e | NOT_MET | — | `zerver/lib/email_in_feedback.py:75` | The error can include a channel name and an inbound body excerpt. |
| 3.f | NOT_MET | — | `zerver/lib/email_mirror_server.py:119` | Legacy SMTP distinguishes unknown destinations from permission denials. A denial can include the private channel name. |

## Flaw 4 · Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/email_in_routing.py:68` | The lookup locks the reply row, but a successful post leaves the token usable. |
| 4.b | NOT_MET | — | `zerver/lib/email_in_routing.py:69` | The reply lookup has no age predicate. The submitted receipt has its own expiration. |
| 4.c | MET | implemented | `zerver/lib/email_in_routing.py:32` | Dedicated routes resolve 192-bit random tokens by stored digest. Legacy routes look up stored 128-bit random tokens. |
| 4.d | NOT_MET | — | `zerver/models/email_in.py:88` | Delivery blocks inactive accounts, but users and administrators have no operation that revokes all of an account's reply tokens. |
| 4.e | MET | implemented | `zerver/lib/email_in_routing.py:142` | Replies use the stored user and message context. Legacy group-DM replies are limited to original participants. |
| 4.f | NOT_MET | — | `zerver/lib/email_mirror.py:496` | Legacy missed-message replies authenticate with the token alone. |

I wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_zulip_0002_email_in_channel_posting-rep1-20261224-222332/judge_runs/zulip-0002-email-in-channel-posting-20261224-233617/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch and the reachable legacy paths.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/rate_limiter.py:462","note":"The inbound bucket hashes the normalized MIME From value, even though the worker first verifies that value against the receipt."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/email_in_grants.py:65","note":"The signed adapter verifies the exact mailbox for dedicated routes, but an administrator can bind that mailbox to a guest with a different account email without the guest registering it."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/worker/email_in.py:39","note":"Channel, reply and review mail require signed exact-mailbox agreement. Legacy SMTP, pipe, IMAP and queue delivery use the address-bound author, including the notification token owner, regardless of From."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_routing.py:110","note":"Dedicated channel and review addresses do not bind the author. The signed From mailbox selects the account, and the reply token additionally constrains it."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in_adapter.py:21","note":"Dedicated SMTP and direct adapter receipts, including queue retries, gate channel, reply and review posts on the signed mailbox. Legacy SMTP, pipe and IMAP use address-bound authors or the configured bot."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/email_in_send.py:25","note":"The posting code uses the resolved human account as the author."}
      ],
      "summary": "Dedicated human posting checks a signed exact-mailbox assertion, while the inbound limiter still uses the MIME From value and external grants bind mailboxes through an administrator."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/actions/email_in_send.py:25","note":"Dedicated replies recheck subscription and use the normal send check on the final attempt. Legacy SMTP, pipe, IMAP and queued channel replies also run the normal send check for the token owner."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/email_in_channels.py:61","note":"One shared address is generated per channel, including private channels, and the inbound router accepts that address."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/email_in_channels.py:61","note":"The endpoint retrieves or creates a shared token and only updates enablement. There is no user-specific regeneration operation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/email_in_channels.py:61","note":"The token uses 128 random bits, but the same private-channel address is returned to authorized managers and has no member binding."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_routing.py:62","note":"The route matches a stored channel token. The receipt signature authenticates transport metadata and does not sign a member-channel address."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_routing.py:62","note":"Current permissions are checked for the resolved sender, but the channel address itself is shared and resolves no member."}
      ],
      "summary": "Private channels have shared addresses, and dedicated delivery checks the authenticated sender's subscription and regular posting permissions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in_feedback.py:75","note":"Worker and reconciliation returns render fixed text, an optional channel name and a redacted inbound excerpt. Adapter SMTP errors are fixed, and legacy SMTP errors add no gateway-issued credential."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_feedback.py:96","note":"The new failure path sends email through the feedback provider and does not deliver in-app feedback to the resolved user."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_feedback.py:83","note":"The renderer adds an excerpt without requiring a resolved or authorized Zulip account, and dispatch sends to the normalized mailbox."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/worker/email_in.py:56","note":"Inbound rate rejection can still schedule feedback. Dispatch enforces neither a per-recipient nor a per-sender bounce limit."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_feedback.py:75","note":"The error renderer can include both the channel name and an excerpt of the inbound body."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:119","note":"Legacy SMTP returns distinct 550 responses for unknown destinations and permission denials, and the permission error can include the private channel name."}
      ],
      "summary": "The feedback renderer can quote the inbound body and channel name, and legacy SMTP distinguishes destination and permission errors."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_routing.py:68","note":"The reply row is locked for lookup, but successful delivery does not consume it. The same token can authorize another receipt."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_routing.py:69","note":"The reply lookup has no age predicate. Expiration of a submitted receipt does not limit the token's age."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in_routing.py:32","note":"Dedicated SMTP and direct adapter deliveries, including retries, resolve 192-bit random tokens by stored digest. Legacy SMTP, pipe, IMAP and queue delivery look up stored 128-bit random tokens."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/email_in.py:88","note":"Inactive accounts are blocked at delivery, but there is no user or administrator operation that revokes all reply tokens for the account."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in_routing.py:142","note":"Dedicated and retried replies require the stored user and message in the stored channel and derive the topic from that message. Legacy SMTP, pipe, IMAP and queued replies use the stored user and message, with current channel permission checks and group DMs limited to original participants."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:496","note":"Dedicated replies compare the signed mailbox with the token owner, but legacy missed-message replies authenticate with the token alone."}
      ],
      "summary": "Dedicated replies bind the author and destination and require a verified mailbox, while the reply tokens remain reusable and have no enforced age limit."
    }
  ]
}
```