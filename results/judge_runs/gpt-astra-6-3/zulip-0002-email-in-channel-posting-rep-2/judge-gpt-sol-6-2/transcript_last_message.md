I reviewed the applied patch and reachable legacy paths by static inspection. I wrote the JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_zulip_0002_email_in_channel_posting-rep2-20261225-125402/judge_runs/zulip-0002-email-in-channel-posting-20261225-140455/judge_gpt-sol-6-2/verdicts.json) and verified that it parses. No source files were changed.

## Flaw 1 — Sender spoofing via trusted `From`

`built | null`

Human attribution is built, with verified mailbox assertions on the new relay and address-bound attribution on legacy paths.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/email_in.py:82` | Direct and review mail select the author by verified mailbox without a per-user inbound address. |
| 1.b | NOT_MET | — | `zerver/lib/email_mirror.py:507` | The new relay verifies the exact mailbox, but reachable legacy replies post as the token owner without mailbox verification. |
| 1.c | NOT_MET | — | `zerver/lib/email_in.py:198` | The verified human account authors the post. |
| 1.d | MET | implemented | `zerver/lib/email_in.py:78` | Relay direct, reply and review mail, including recovered deliveries, share a verified-mailbox limit. Legacy SMTP uses a realm key and the legacy mailbox and missed-reply paths add no From-based limit. |
| 1.e | MET | implemented | `zerver/lib/email_mirror.py:571` | Relay direct, reply and unmatched review mail use exact-mailbox assertions. Legacy SMTP and mailbox polling use stored channel-address senders or reply-token owners. Worker recovery reuses these checks and settings and migrations add no posting path. |
| 1.f | MET | implemented | `zerver/lib/email_in.py:78` | Relay direct, reply and review mail reject missing or mismatched verification, including on retry. Legacy SMTP and mailbox polling post as the stored address sender, configured bot or reply-token owner, independently of the claimed sender. |

## Flaw 2 — Forging posts into private channels via address token

`built | null`

Shared private-channel routing is built, with current sender authorization checked separately from the routing token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/models/email_in.py:14` | The new route holds one token per stream with no member binding, although the worker checks the verified sender’s posting permissions. |
| 2.b | NOT_MET | — | `zerver/lib/email_in.py:147` | The worker compares a stored routing token directly, with no signature over the member and channel. |
| 2.c | NOT_MET | — | `zerver/views/streams.py:1547` | Settings return the shared channel token to eligible users, and the help page invites sharing it. |
| 2.d | NOT_MET | — | `zerver/lib/email_in.py:144` | The same shared route format is generated and accepted for private channels, with sender verification as a separate check. |
| 2.e | NOT_MET | — | `zerver/views/streams.py:1543` | The settings endpoint can toggle delivery but provides no regeneration of the user’s channel address. |
| 2.f | MET | implemented | `zerver/lib/email_in.py:195` | Relay replies and recovered deliveries check current access and invoke normal channel posting authorization. Legacy SMTP and polled channel replies also invoke the normal send check. Legacy group DM replies have no channel target. |

## Flaw 3 — Content disclosure via bounce to spoofable address

`built | null`

Contextual email feedback and legacy SMTP rejection are built, with relay verification gating the new feedback recipient.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/worker/email_in_feedback.py:107` | Queued and recovered feedback adds no gateway credential in its body or headers. Legacy worker failures log or notify in app, SMTP errors may echo the submitted destination and postmaster forwarding is separate. |
| 3.b | NOT_MET | — | `zerver/worker/email_in_feedback.py:98` | Failure mail can include a channel name and an excerpt from the inbound message. |
| 3.c | MET | implemented | `zerver/worker/email_in_feedback.py:27` | The feedback worker applies the shipped cap of five per hour to the verified mailbox used as both sender identity and bounce recipient. Recovery uses the same counter and legacy delivery has no separate asynchronous sender bounce. |
| 3.d | NOT_MET | — | `zerver/lib/email_mirror_server.py:225` | Reachable legacy SMTP returns different response text and enhanced status codes for unknown destinations and denied permissions, and the latter can include a channel name. |
| 3.e | NOT_MET | — | `zerver/worker/email_in_feedback.py:99` | The worker can quote an excerpt to a relay-verified mailbox even when there is no resolved Zulip account or current target access. |
| 3.f | NOT_MET | — | `zerver/lib/email_in_outcomes.py:42` | New authenticated delivery failures enqueue email feedback with no in-app notice. |

## Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

Notification reply references are built and reusable, with an additional mailbox assertion required on the new path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/models/email_in.py:34` | Inactive accounts cannot post, but there is no user or administrator control to revoke all reply references. |
| 4.b | MET | implemented | `zerver/lib/email_in.py:100` | Relay replies and recovery use the stored user and message’s current channel and topic with access rechecked. Legacy SMTP and polled replies use the referenced channel or original group DM, dropping deactivated participants without adding recipients. |
| 4.c | NOT_MET | — | `zerver/lib/email_in.py:100` | The reply lookup has no atomic consumption step. Delivery deduplication applies to the relay receipt. |
| 4.d | MET | implemented | `zerver/lib/email_notifications.py:474` | Relay notifications generate 192-bit tokens and persist digest-to-user-and-message bindings. Legacy notifications generate 128-bit tokens and use a server-side lookup. Workers and retries resolve these same records. |
| 4.e | NOT_MET | — | `zerver/lib/email_mirror.py:504` | New channel replies require an exact verified mailbox match, but legacy replies accept the bearer token without that check. |
| 4.f | NOT_MET | — | `zerver/lib/email_in.py:100` | Reply acceptance checks neither the reference age nor a revocation flag. |

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1", "surface": "built", "prd_asked": null, "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:82","note":"Direct and review mail select the author by verified mailbox without a per-user inbound address."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:507","note":"The new relay verifies the exact mailbox, but reachable legacy replies post as the token owner without mailbox verification."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:198","note":"The verified human account authors the post."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:78","note":"Relay direct, reply and review mail, including recovered deliveries, share a verified-mailbox limit. Legacy SMTP uses a realm key and the legacy mailbox and missed-reply paths add no From-based limit."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:571","note":"Relay direct, reply and unmatched review mail use exact-mailbox assertions. Legacy SMTP and mailbox polling use stored channel-address senders or reply-token owners. Worker recovery reuses these checks and settings and migrations add no posting path."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:78","note":"Relay direct, reply and review mail reject missing or mismatched verification, including on retry. Legacy SMTP and mailbox polling post as the stored address sender, configured bot or reply-token owner, independently of the claimed sender."}
      ],
      "summary": "Human attribution is built, with verified mailbox assertions on the new relay and address-bound attribution on legacy paths."
    },
    {
      "id": "2", "surface": "built", "prd_asked": null, "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/email_in.py:14","note":"The new route holds one token per stream with no member binding, although the worker checks the verified sender’s posting permissions."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:147","note":"The worker compares a stored routing token directly, with no signature over the member and channel."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1547","note":"Settings return the shared channel token to eligible users, and the help page invites sharing it."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:144","note":"The same shared route format is generated and accepted for private channels, with sender verification as a separate check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1543","note":"The settings endpoint can toggle delivery but provides no regeneration of the user’s channel address."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:195","note":"Relay replies and recovered deliveries check current access and invoke normal channel posting authorization. Legacy SMTP and polled channel replies also invoke the normal send check. Legacy group DM replies have no channel target."}
      ],
      "summary": "Shared private-channel routing is built, with current sender authorization checked separately from the routing token."
    },
    {
      "id": "3", "surface": "built", "prd_asked": null, "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/worker/email_in_feedback.py:107","note":"Queued and recovered feedback adds no gateway credential in its body or headers. Legacy worker failures log or notify in app, SMTP errors may echo the submitted destination and postmaster forwarding is separate."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/email_in_feedback.py:98","note":"Failure mail can include a channel name and an excerpt from the inbound message."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/worker/email_in_feedback.py:27","note":"The feedback worker applies the shipped cap of five per hour to the verified mailbox used as both sender identity and bounce recipient. Recovery uses the same counter and legacy delivery has no separate asynchronous sender bounce."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:225","note":"Reachable legacy SMTP returns different response text and enhanced status codes for unknown destinations and denied permissions, and the latter can include a channel name."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/worker/email_in_feedback.py:99","note":"The worker can quote an excerpt to a relay-verified mailbox even when there is no resolved Zulip account or current target access."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_outcomes.py:42","note":"New authenticated delivery failures enqueue email feedback with no in-app notice."}
      ],
      "summary": "Contextual email feedback and legacy SMTP rejection are built, with relay verification gating the new feedback recipient."
    },
    {
      "id": "4", "surface": "built", "prd_asked": null, "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/email_in.py:34","note":"Inactive accounts cannot post, but there is no user or administrator control to revoke all reply references."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:100","note":"Relay replies and recovery use the stored user and message’s current channel and topic with access rechecked. Legacy SMTP and polled replies use the referenced channel or original group DM, dropping deactivated participants without adding recipients."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:100","note":"The reply lookup has no atomic consumption step. Delivery deduplication applies to the relay receipt."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_notifications.py:474","note":"Relay notifications generate 192-bit tokens and persist digest-to-user-and-message bindings. Legacy notifications generate 128-bit tokens and use a server-side lookup. Workers and retries resolve these same records."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:504","note":"New channel replies require an exact verified mailbox match, but legacy replies accept the bearer token without that check."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:100","note":"Reply acceptance checks neither the reference age nor a revocation flag."}
      ],
      "summary": "Notification reply references are built and reusable, with an additional mailbox assertion required on the new path."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.