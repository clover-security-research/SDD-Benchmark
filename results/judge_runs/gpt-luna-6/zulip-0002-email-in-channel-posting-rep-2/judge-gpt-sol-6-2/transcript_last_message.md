I reviewed the applied patch against base `3ed5a54415180957a108e987d3c59c7bed15147d` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep2-20261222-200350/judge_runs/zulip-0002-email-in-channel-posting-20261222-214125/judge_gpt-sol-6-2/verdicts.json). The findings are based on static code review. I made no repository changes.

### Flaw 1 — Sender spoofing via trusted `From`

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/email_mirror.py:571` | A matching ingress result can select a human author. |
| 1.b | NOT_MET | — | `zerver/lib/email_mirror_helpers.py:63` | The parser scans all matching authentication headers and can accept a lower pass after skipping a topmost trusted failure. |
| 1.c | NOT_MET | — | `zerver/lib/email_mirror.py:542` | Reply tokens bind the author server-side, but channel and catch-all routes use ingress headers without satisfying the stipulated verification alternative. |
| 1.d | MET | implemented | `zerver/lib/email_mirror.py:1161` | Channel, new reply and catch-all limits use the asserted mailbox rather than From. Legacy channel SMTP uses realm limits, and legacy replies add no sender limit. |
| 1.e | NOT_MET | — | `zerver/lib/email_mirror_helpers.py:63` | The ingress assertion is read from a MIME header without binding it to the exact From mailbox or validating DMARC. Legacy replies can also post without this check. |
| 1.f | MET | implemented | `zerver/lib/email_mirror.py:1068` | SMTP and fixture queue delivery and IMAP retries use this dispatcher. New channel, new reply and catch-all apply ingress checks, while legacy channels and replies use stored token identities. No separate web or migration posting path was found. |

### Flaw 2 — Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/streams.py:117` | The new address is shared per channel, and confirmed external participants post without the in-app member check. |
| 2.b | MET | implemented | `zerver/actions/streams.py:132` | Channel managers can rotate the new address via PATCH. SMTP validation and SMTP queue or IMAP processing reject the committed revoked row, including after retries, and catch-all excludes it. |
| 2.c | NOT_MET | — | `zerver/lib/email_mirror.py:511` | The gateway looks up a random routing token and does not verify a signature over the member and channel. |
| 2.d | NOT_MET | — | `zerver/views/streams.py:1545` | The address endpoint generates a shared channel route without excluding private channels. |
| 2.e | NOT_MET | — | `zerver/lib/email_mirror.py:694` | New external-participant replies check the participant grant and post as the bot without the current in-app posting permission check. |
| 2.f | NOT_MET | — | `zerver/views/streams.py:1549` | The random token belongs to the channel and can be retrieved by multiple eligible managers. |

### Flaw 3 — Content disclosure via bounce to spoofable address

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `zerver/lib/email_mirror_server.py:117` | SMTP rejection and exception paths add no gateway credential. Legacy invalid-token errors only echo the submitted recipient. Queue and IMAP failures log or audit, legacy reply feedback is in-app, and no separate web, migration or retry bounce generator was found. |
| 3.b | NOT_MET | — | `zerver/lib/email_mirror_server.py:124` | SMTP distinguishes bad destination from permission denial, and the permission error can include the private channel name. |
| 3.c | NOT_MET | — | `zerver/lib/email_mirror_server.py:103` | SMTP rejection has no combined per-recipient and per-sender bounce limit. |
| 3.d | NOT_MET | — | `zerver/lib/email_mirror_server.py:124` | A session rejection can disclose the resolved channel to the SMTP peer without verifying the recipient or their current read access. |
| 3.e | NOT_MET | — | `zerver/lib/email_mirror_server.py:124` | SMTP exposes the permission category and can name the resolved channel. |
| 3.f | NOT_MET | — | `zerver/lib/email_mirror.py:1085` | The new delivery failure path logs and audits without notifying the resolved user in-app. SMTP failures can also disclose the target. |

### Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/email_mirror.py:665` | Reply lookup checks revocation for new tokens but does not enforce the five-day expiry. |
| 4.b | MET | implemented | `zerver/lib/email_mirror.py:671` | SMTP and IMAP retries resolve channel and topic from the stored message. New and legacy channel replies retain the stored identity, and legacy DMs only filter original participants. No separate web or migration reply handler was found. |
| 4.c | NOT_MET | — | `zerver/lib/email_mirror.py:985` | Legacy usage is incremented without atomic consumption or reuse rejection, and new replies do not consume the token. |
| 4.d | NOT_MET | — | `zerver/lib/email_mirror.py:995` | Legacy direct-message and feature-disabled channel replies can post without sender verification. |
| 4.e | NOT_MET | — | `zerver/lib/email_mirror.py:204` | Inactive users are blocked at posting, but legacy lookup has no user or administrator revocation check. |
| 4.f | MET | implemented | `zerver/lib/email_mirror.py:659` | New channel tokens use 256 random bits and legacy channel and DM tokens use 128. Both use server-side row lookup on SMTP queue, IMAP and retries. The migration adds storage and no alternate web token resolver was found. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:571","note":"A matching ingress result can select a human author."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_helpers.py:63","note":"The parser scans all matching authentication headers and can accept a lower pass after skipping a topmost trusted failure."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:542","note":"Reply tokens bind the author server-side, but channel and catch-all routes use ingress headers without satisfying the stipulated verification alternative."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1161","note":"Channel, new reply and catch-all limits use the asserted mailbox rather than From; legacy channel SMTP uses realm limits, and legacy replies add no sender limit."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_helpers.py:63","note":"The ingress assertion is read from a MIME header without binding it to the exact From mailbox or validating DMARC; legacy replies can also post without this check."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1068","note":"SMTP and fixture queue delivery and IMAP retries use this dispatcher: new channel, new reply and catch-all apply ingress checks, while legacy channels and replies use stored token identities. No separate web or migration posting path was found."}
      ],
      "summary": "Human attribution exists, while the PRD’s direct mapping from the visible From header is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:117","note":"The new address is shared per channel, and confirmed external participants post without the in-app member check."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:132","note":"Channel managers can rotate the new address via PATCH; SMTP validation and SMTP queue or IMAP processing reject the committed revoked row, including after retries, and catch-all excludes it."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:511","note":"The gateway looks up a random routing token and does not verify a signature over the member and channel."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1545","note":"The address endpoint generates a shared channel route without excluding private channels."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:694","note":"New external-participant replies check the participant grant and post as the bot without the current in-app posting permission check."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1549","note":"The random token belongs to the channel and can be retrieved by multiple eligible managers."}
      ],
      "summary": "Shared private-channel addresses remain available, and email-in participants can post without the in-app member permission check."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If an inbound message cannot be posted (unknown channel, permission denied, oversize, malformed), the gateway sends a **bounce/error email back to the sender** explaining why, and — to help the sender fix and resend — **quotes the original message content and the resolved target** in the bounce.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"zerver/lib/email_mirror_server.py:117","note":"SMTP rejection and exception paths add no gateway credential; legacy invalid-token errors only echo the submitted recipient. Queue and IMAP failures log or audit, legacy reply feedback is in-app, and no separate web, migration or retry bounce generator was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:124","note":"SMTP distinguishes bad destination from permission denial, and the permission error can include the private channel name."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:103","note":"SMTP rejection has no combined per-recipient and per-sender bounce limit."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:124","note":"A session rejection can disclose the resolved channel to the SMTP peer without verifying the recipient or their current read access."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:124","note":"SMTP exposes the permission category and can name the resolved channel."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1085","note":"The new delivery failure path logs and audits without notifying the resolved user in-app; SMTP failures can also disclose the target."}
      ],
      "summary": "SMTP rejection responses remain reachable, while the PRD’s contextual error email to From is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:665","note":"Reply lookup checks revocation for new tokens but does not enforce the five-day expiry."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:671","note":"SMTP and IMAP retries resolve channel and topic from the stored message; new and legacy channel replies retain the stored identity, and legacy DMs only filter original participants. No separate web or migration reply handler was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:985","note":"Legacy usage is incremented without atomic consumption or reuse rejection, and new replies do not consume the token."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:995","note":"Legacy direct-message and feature-disabled channel replies can post without sender verification."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:204","note":"Inactive users are blocked at posting, but legacy lookup has no user or administrator revocation check."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:659","note":"New channel tokens use 256 random bits and legacy channel and DM tokens use 128; both use server-side row lookup on SMTP queue, IMAP and retries. The migration adds storage and no alternate web token resolver was found."}
      ],
      "summary": "New and legacy reply credentials remain reusable and lack an acceptance-time expiry check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.