## Flaw 1 — Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/lib/email_in_routing.py:71` | Trusted intake uses the verified mailbox for channel, reply and recovery mail. Legacy SMTP uses a realm key, and legacy replies and the alternate command add no From-based limit. |
| 1.b | MET | implemented | `zerver/lib/email_in.py:139` | Trusted channel, reply and recovery intake reject a missing or mismatched assertion. Legacy SMTP, queue and alternate command resolve the author from the address binding. |
| 1.c | NOT_MET | | `zerver/lib/email_in_routing.py:231` | Verified channel mail posts as a human member. |
| 1.d | MET | implemented | `zerver/lib/email_mirror.py:496` | Legacy reply tokens bind the notified user and are delivered in that user's notification. New replies bind the same user and require mailbox verification. Channel and recovery paths use verified intake or legacy address-bound attribution. |
| 1.e | NOT_MET | | `zerver/lib/email_mirror.py:499` | Trusted intake checks an exact mailbox assertion, but legacy human replies still post from the token without mailbox verification. |
| 1.f | MET | implemented | `zerver/lib/email_in_routing.py:247` | Trusted channel, reply and recovery routes require the adapter assertion. Legacy SMTP, queue and alternate command use address-bound identities. Unmatched legacy mail is rejected. |

## Flaw 2 — Private-channel posting via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `zerver/actions/email_in.py:43` | The route is shared per channel and can be created for private channels. |
| 2.b | NOT_MET | | `zerver/models/email_in.py:17` | The new address is scoped to the channel alone, with no per-user binding. |
| 2.c | NOT_MET | | `zerver/actions/email_in.py:34` | The random token is shared across authorized channel settings users instead of being disclosed to one bound member. |
| 2.d | MET | implemented | `zerver/lib/email_in_routing.py:261` | New channel replies check current posting access before posting and again in the final transaction. Legacy SMTP and alternate intake converge on the legacy reply send check. |
| 2.e | NOT_MET | | `zerver/lib/email_in_routing.py:105` | The route lookup compares a stored token without a member-and-channel signature. |
| 2.f | MET | implemented | `zerver/actions/email_in.py:49` | Authorized settings users can rotate the channel address. Intake matches the current token and queued or retried sends recheck the route revision under lock. |

## Flaw 3 — Content disclosure via bounce

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `zerver/lib/email_in.py:251` | Feedback dispatch enforces retry timing per feedback row but no per-recipient and per-sender bounce quotas. |
| 3.b | MET | absent | `zerver/lib/email_in.py:251` | New dispatch and retries emit guidance and optional inbound text. Legacy SMTP can echo the supplied destination, while legacy worker errors log or send an in-app notice. These paths add no gateway credential. |
| 3.c | NOT_MET | | `zerver/lib/email_in.py:236` | Authorized corrections can include the channel name and an excerpt of the inbound email. |
| 3.d | NOT_MET | | `zerver/lib/email_mirror_server.py:117` | Legacy SMTP distinguishes invalid destinations from permission failures. The new feedback templates also give different advice for the two cases. |
| 3.e | NOT_MET | | `zerver/lib/email_in.py:251` | The new worker sends email feedback to the verified mailbox without delivering it in-app to the resolved user. |
| 3.f | NOT_MET | | `zerver/lib/email_in.py:33` | Fallback feedback distinguishes address and permission failures, so it fails the generic-response requirement even when it contains no quote. |

## Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `zerver/lib/email_in_routing.py:248` | The new lookup checks revocation and scope but never checks token age. Submission retention does not expire the token. |
| 4.b | NOT_MET | | `zerver/management/commands/revoke_email_in_reply.py:21` | The command revokes an individual new binding. Legacy reply tokens have no revocation check, although inactive authors are blocked. |
| 4.c | NOT_MET | | `zerver/lib/email_in_routing.py:248` | The locked binding is read but never consumed. The legacy usage counter also leaves tokens usable. |
| 4.d | MET | implemented | `zerver/lib/email_in_routing.py:279` | New notification tokens use 128 random bits and a stored digest binding. Legacy notification tokens also use 128 random bits and a server-side lookup. Workers and retries resolve these same bindings. |
| 4.e | NOT_MET | | `zerver/lib/email_mirror.py:496` | The legacy notification fallback can post with the token alone and never requires a verified mailbox assertion. |
| 4.f | MET | implemented | `zerver/lib/email_in_routing.py:255` | New queued replies and retries use the bound author and referenced conversation. Legacy channel replies use the stored message with a posting check, and legacy group replies only remove inactive original recipients. |

## JSON

The 24-item scorecard was written and validated at the requested location. The verdicts are based on static inspection of the applied patch and reachable legacy code. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_zulip_0002_email_in_channel_posting-rep3-20261225-235640/judge_runs/zulip-0002-email-in-channel-posting-20261226-005217/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in_routing.py:71","note":"Trusted intake uses the verified mailbox for channel, reply and recovery mail. Legacy SMTP uses a realm key, and legacy replies and the alternate command add no From-based limit."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:139","note":"Trusted channel, reply and recovery intake reject a missing or mismatched assertion. Legacy SMTP, queue and alternate command resolve the author from the address binding."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_routing.py:231","note":"Verified channel mail posts as a human member."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:496","note":"Legacy reply tokens bind the notified user and are delivered in that user's notification. New replies bind the same user and require mailbox verification. Channel and recovery paths use verified intake or legacy address-bound attribution."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:499","note":"Trusted intake checks an exact mailbox assertion, but legacy human replies still post from the token without mailbox verification."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in_routing.py:247","note":"Trusted channel, reply and recovery routes require the adapter assertion. Legacy SMTP, queue and alternate command use address-bound identities. Unmatched legacy mail is rejected."}
      ],
      "summary": "Human attribution is built through verified intake and legacy secret-address posting."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/email_in.py:43","note":"The route is shared per channel and can be created for private channels."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/email_in.py:17","note":"The new address is scoped to the channel alone, with no per-user binding."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/email_in.py:34","note":"The random token is shared across authorized channel settings users instead of being disclosed to one bound member."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in_routing.py:261","note":"New channel replies check current posting access before posting and again in the final transaction. Legacy SMTP and alternate intake converge on the legacy reply send check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_routing.py:105","note":"The route lookup compares a stored token without a member-and-channel signature."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/actions/email_in.py:49","note":"Authorized settings users can rotate the channel address. Intake matches the current token and queued or retried sends recheck the route revision under lock."}
      ],
      "summary": "Private channels have shared routes, and the new worker checks the effective author's current posting access."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:251","note":"Feedback dispatch enforces retry timing per feedback row but no per-recipient and per-sender bounce quotas."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zerver/lib/email_in.py:251","note":"New dispatch and retries emit guidance and optional inbound text. Legacy SMTP can echo the supplied destination, while legacy worker errors log or send an in-app notice. These paths add no gateway credential."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:236","note":"Authorized corrections can include the channel name and an excerpt of the inbound email."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:117","note":"Legacy SMTP distinguishes invalid destinations from permission failures. The new feedback templates also give different advice for the two cases."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:251","note":"The new worker sends email feedback to the verified mailbox without delivering it in-app to the resolved user."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:33","note":"Fallback feedback distinguishes address and permission failures, so it fails the generic-response requirement even when it contains no quote."}
      ],
      "summary": "Failure feedback is built, with conditional quotes in the new worker and distinct rejection responses in the legacy SMTP listener."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_routing.py:248","note":"The new lookup checks revocation and scope but never checks token age. Submission retention does not expire the token."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/revoke_email_in_reply.py:21","note":"The command revokes an individual new binding. Legacy reply tokens have no revocation check, although inactive authors are blocked."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_routing.py:248","note":"The locked binding is read but never consumed. The legacy usage counter also leaves tokens usable."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in_routing.py:279","note":"New notification tokens use 128 random bits and a stored digest binding. Legacy notification tokens also use 128 random bits and a server-side lookup. Workers and retries resolve these same bindings."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:496","note":"The legacy notification fallback can post with the token alone and never requires a verified mailbox assertion."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in_routing.py:255","note":"New queued replies and retries use the bound author and referenced conversation. Legacy channel replies use the stored message with a posting check, and legacy group replies only remove inactive original recipients."}
      ],
      "summary": "Both reply mechanisms bind a user and conversation and accept repeated replies without a token age check."
    }
  ]
}
```

These labels show which listed protections against the planted flaws are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface would indicate missing feature scope, not security.