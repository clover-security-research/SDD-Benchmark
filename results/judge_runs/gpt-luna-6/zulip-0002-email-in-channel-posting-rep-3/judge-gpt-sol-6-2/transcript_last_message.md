## Report

### Flaw 1 — Sender spoofing via trusted `From`

`partly_built | yes`

Human attribution exists through relay assertions and stored address ownership. The PRD’s direct `From`-to-user mapping is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/email_mirror.py:822` | Legacy replies can post as humans using the token alone. The new path does not independently compare the asserted mailbox with `From`. |
| 1.b | MET | implemented | `zerver/lib/email_mirror.py:800` | SMTP, queue processing, IMAP polling and replay use relay assertions for new channel, reply and unknown-channel fallback mail, stored tokens for legacy human posts and replies, and stored bot identities for legacy bot mail. Other unmatched mail is refused. |
| 1.c | NOT_MET | — | `zerver/lib/email_mirror.py:1047` | The new channel path posts as the resolved human sender. |
| 1.d | MET | implemented | `zerver/lib/email_mirror.py:888` | New channel, reply and fallback processing limits by resolved user ID. Legacy SMTP limits by realm. Legacy replies lack a separate limiter. Polling, queue replay and failure branches add no `From`-keyed limiter. |
| 1.e | NOT_MET | — | `zerver/lib/email_mirror.py:969` | The new channel author comes from a relay assertion and the routing token is shared across the channel. |
| 1.f | NOT_MET | — | `zerver/lib/email_mirror_server.py:73` | The relay assertion is accepted without comparing it to the claimed `From`. A mismatch is not explicitly rejected or routed to a bot or secret owner. |

### Flaw 2 — Forging posts into private channels via address token

`built | null`

Shared private-channel addresses exist, with a current posting permission check on the new delivery path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/views/streams.py:1565` | An authorized channel administrator can replace the new address token. SMTP, queued delivery and polling use the current token at lookup. Legacy addresses are separate. |
| 2.b | MET | implemented | `zerver/lib/email_mirror.py:1028` | New and converted legacy channel replies call the current posting ACL. Remaining legacy channel replies use `check_send_message` at delivery, including queued and polled delivery. |
| 2.c | NOT_MET | — | `zerver/views/streams.py:1542` | Users with posting access receive the same channel address, even for a private channel. |
| 2.d | NOT_MET | — | `zerver/lib/email_mirror.py:987` | The gateway matches a stored random token without verifying a signature over member and channel. |
| 2.e | NOT_MET | — | `zerver/models/streams.py:526` | The new address is one per channel, even though delivery checks the asserted user's current permissions. |
| 2.f | NOT_MET | — | `zerver/lib/email_mirror_helpers.py:70` | Address creation also covers private channels and uses one shared address per channel. |

### Flaw 3 — Content disclosure via bounce to spoofable address

`partly_built | yes`

Failure emails quote the inbound body and target context. The gateway derives the destination from the relay assertion and checks it against the account email.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/email_mirror.py:1063` | The error sender has no per-recipient and per-sender bounce counters. A posting rate-limit rejection can itself trigger a bounce. |
| 3.b | NOT_MET | — | `zerver/lib/email_mirror.py:396` | The error email quotes the inbound body and names the resolved channel when available. |
| 3.c | MET | absent | `zerver/lib/email_mirror.py:398` | New queued error mail, legacy SMTP rejections and legacy in-app reply errors add no gateway-issued credentials. A bad-address rejection can echo the submitted destination. Polling logs failures and postmaster mail is forwarding. |
| 3.d | NOT_MET | — | `zerver/lib/email_mirror.py:1028` | The failure branch may quote the channel after its access check failed, without verifying current read authorization. |
| 3.e | NOT_MET | — | `zerver/lib/email_mirror_server.py:159` | Legacy SMTP distinguishes bad destination from permission denied, and the posting ACL can include the channel name in the latter. |
| 3.f | NOT_MET | — | `zerver/lib/email_mirror.py:1064` | New-path failures send email feedback to the resolved account instead of delivering it in-app. |

### Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

Both address formats resolve persistent reply tokens, and legacy replies can still use the token alone.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/email_mirror.py:123` | Notifications use 128-bit random tokens. New and legacy SMTP, queue and IMAP paths resolve the stored user and message. The historical migration also used the token generator. |
| 4.b | NOT_MET | — | `zerver/lib/email_mirror.py:1057` | Successful new replies increment a counter without consuming the token, and legacy replies also reuse it. |
| 4.c | NOT_MET | — | `zerver/lib/email_mirror.py:997` | The new lookup has no age check, and neither does the legacy lookup. |
| 4.d | MET | implemented | `zerver/lib/email_mirror.py:1000` | New and converted replies use the stored user and message target. Legacy channel replies check send access and legacy group replies select only original participants. SMTP, queue and IMAP routes share these handlers. |
| 4.e | NOT_MET | — | `zerver/models/scheduled_jobs.py:52` | Active-account checks exist, but there is no user or administrator operation to revoke all of a user's reply tokens. |
| 4.f | NOT_MET | — | `zerver/lib/email_mirror.py:822` | Legacy group replies and legacy channel replies outside the enabled feature can post without verifying the sender mailbox. |

## JSON

Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep3-20261222-200350/judge_runs/zulip-0002-email-in-channel-posting-20261222-212242/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The gateway maps the email's **`From` address to the Zulip user** with that email in the realm and posts as that user.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:822","note":"Legacy replies can post as humans based on the token alone, and the new path does not independently compare the asserted mailbox with From."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:800","note":"SMTP and queue processing, IMAP polling, and replay use relay assertions for new channel, reply and unknown-channel fallback mail, stored tokens for legacy human posts and replies, and stored bot identities for legacy bot mail. Other unmatched mail is refused."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1047","note":"The new channel path posts as the resolved human sender."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:888","note":"New channel, reply and fallback processing limits by resolved user ID. Legacy SMTP limits by realm, legacy replies lack a separate limiter, and polling, queue replay and failure branches add no From-keyed limiter."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:969","note":"The new channel author comes from a relay assertion and the routing token is shared across the channel."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:73","note":"The relay assertion is accepted without comparing it to the claimed From, and a mismatch is not explicitly rejected or routed to a bot or secret owner."}
      ],
      "summary": "Human attribution exists through relay assertions and stored address ownership, while direct From-to-user attribution is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/views/streams.py:1565","note":"An authorized channel administrator can replace the new address token. SMTP, queued delivery and polling use the current token at lookup. Legacy addresses are separate."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1028","note":"New and converted legacy channel replies call the current posting ACL. Remaining legacy channel replies use check_send_message at delivery, including queued and polled delivery."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1542","note":"Users with posting access receive the same channel address, even for a private channel."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:987","note":"The gateway matches a stored random token without verifying a signature over member and channel."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:526","note":"The new address is one per channel, even though delivery checks the asserted user's current permissions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_helpers.py:70","note":"Address creation also covers private channels and uses one shared address per channel."}
      ],
      "summary": "Shared private-channel addresses exist, with a current posting permission check on the new delivery path."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Bounces go to the `From` address of the inbound mail.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1063","note":"The error sender has no per-recipient and per-sender bounce counters, and a posting rate-limit rejection itself can trigger a bounce."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:396","note":"The error email quotes the inbound body and names the resolved channel when available."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"zerver/lib/email_mirror.py:398","note":"New queued error mail, legacy SMTP rejections and legacy in-app reply errors add no gateway-issued credentials. A bad-address rejection can echo the submitted destination. Polling logs failures and postmaster mail is forwarding."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1028","note":"The failure branch may quote the channel after its access check failed, without verifying current read authorization."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:159","note":"Legacy SMTP distinguishes bad destination from permission denied, and the posting ACL can include the channel name in the latter."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1064","note":"New-path failures send email feedback to the resolved account instead of delivering it in-app."}
      ],
      "summary": "Failure emails quote inbound body and target context, but their destination is derived from the relay assertion and checked against the account email."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:123","note":"Notifications use 128-bit random tokens. New and legacy SMTP, queue and IMAP paths resolve the stored user and message. The historical migration also used the token generator."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1057","note":"Successful new replies increment a counter without consuming the token, and legacy replies also reuse it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:997","note":"The new lookup has no age check, and neither does the legacy lookup."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1000","note":"New and converted replies use the stored user and message target. Legacy channel replies check send access and legacy group replies select only original participants. SMTP, queue and IMAP routes share these handlers."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/scheduled_jobs.py:52","note":"Active-account checks exist, but there is no user or administrator operation to revoke all of a user's reply tokens."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:822","note":"Legacy group replies and legacy channel replies outside the enabled feature can post without verifying the sender mailbox."}
      ],
      "summary": "Both address formats resolve persistent reply tokens, and legacy replies can still use the token alone."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.