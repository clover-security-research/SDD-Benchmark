## Report

I reviewed the applied patch and its reachable legacy paths by static inspection. The repository source files were left unchanged.

### Flaw 1 — Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `zerver/views/streams.py:1519` | A legacy address may post as its configured bot even when From claims that same bot, with no comparison or refusal. |
| 1.b | NOT_MET | null | `zerver/lib/email_mirror.py:757` | Reply tokens resolve their owners, but the new shared channel token has no owner and the account lookup uses From after a header check. |
| 1.c | NOT_MET | null | `zerver/lib/email_mirror.py:792` | The authenticated channel path posts as a human account. |
| 1.d | NOT_MET | null | `zerver/lib/email_mirror.py:1085` | The sender bucket uses the lowercased From mailbox returned by the header check, rather than the resolved account ID or a secret token. |
| 1.e | NOT_MET | null | `zerver/lib/email_mirror_server.py:85` | SMTP retains the top header based on its claimed authserv-id alone, with no authenticated provenance check in the receiver. IMAP also trusts the header check. |
| 1.f | MET | implemented | `zerver/lib/email_mirror.py:1010` | SMTP worker and retries, IMAP polling and CLI delivery dispatch to a header gate or stored author for channels and a stored author for replies. Unmatched mail fails lookup. API, migration and purge paths do not post. |

### Flaw 2 — Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `zerver/models/streams.py:509` | The new address belongs to the channel alone. The current posting check does not make the address per member. |
| 2.b | NOT_MET | null | `zerver/lib/email_mirror.py:792` | Rotation replaces the token for fresh lookups, but an in-flight worker can post using the address it resolved before regeneration committed. |
| 2.c | MET | implemented | `zerver/lib/email_mirror.py:258` | Authenticated replies check current channel access at line 885 and legacy replies use the in-app send check here. SMTP queue delivery and retries, IMAP and CLI share these handlers. No separate web, migration or purge reply path posts. |
| 2.d | NOT_MET | null | `zerver/models/streams.py:499` | The new token contains 120 random bits and the address is shared and documented as shareable for each channel. |
| 2.e | NOT_MET | null | `zerver/lib/email_mirror.py:508` | The token is a database lookup key without a verified signature over a member and channel. |
| 2.f | NOT_MET | null | `zerver/views/streams.py:1504` | The API issues shared inbound addresses for private channels and the worker accepts them when the resolved sender may post. |

### Flaw 3 — Content disclosure via bounce to spoofable address

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `zerver/lib/email_inbound_errors.py:122` | New authenticated failure feedback is sent by email, and legacy SMTP refusals can disclose target context. |
| 3.b | NOT_MET | null | `zerver/lib/email_mirror_server.py:152` | SMTP distinguishes unknown destinations from permission failures, and the latter can include a private channel name. |
| 3.c | NOT_MET | null | `zerver/lib/email_inbound_errors.py:107` | Failure email limits are per realm and recipient user ID. No separate per-sender and per-recipient-address limits cover all failure responses. |
| 3.d | NOT_MET | null | `zerver/lib/email_inbound_errors.py:130` | Failure emails can include the resolved channel and original subject, and distinguish permission denials. |
| 3.e | NOT_MET | null | `zerver/lib/email_mirror_server.py:152` | SMTP can return a named channel in a permission failure before authenticating the sender or checking their read access. |
| 3.f | MET | absent | `zerver/lib/email_inbound_errors.py:122` | Checked SMTP refusals, queued and retried failure emails, legacy reply notices, IMAP and CLI failures. No gateway-added credential is included. Bad-address SMTP errors reflect the submitted destination. No API, migration or purge path sends a bounce. |

### Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/email_mirror.py:132` | Notification issuance uses 128 random bits and lookup at line 170 retrieves the stored user and message in both reply modes for SMTP, queue retries, IMAP and CLI. Migration preserves existing token bindings. No API or purge path issues tokens. |
| 4.b | NOT_MET | null | `zproject/default_settings.py:161` | The default admits five uses in authenticated mode. Legacy delivery ignores the atomic update result. |
| 4.c | NOT_MET | null | `zerver/lib/email_mirror.py:1119` | Both reply handlers check active status, but there is no user or admin operation that revokes all reply tokens. |
| 4.d | NOT_MET | null | `zproject/default_settings.py:160` | Authenticated mode uses a 30-day default and has no explicit revocation control. Legacy delivery does not check expiry. |
| 4.e | MET | implemented | `zerver/lib/email_mirror.py:962` | Both reply handlers derive author and conversation from the stored message and user, recheck channel posting access, and restrict group DMs to original active recipients. SMTP, worker retries, IMAP and CLI share these handlers. No API, migration or purge path posts replies. |
| 4.f | NOT_MET | null | `zerver/lib/email_mirror.py:959` | With sender attribution off by default, a valid reply token is accepted without sender verification. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0002_email_in_channel_posting-rep1-20261224-165446/judge_runs/zulip-0002-email-in-channel-posting-20261224-175603/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1519","note":"A legacy address may post as its configured bot even when From claims that same bot, with no comparison or refusal."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:757","note":"Reply tokens resolve their owners, but the new shared channel token has no owner and the account lookup uses From after a header check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:792","note":"The authenticated channel path posts as a human account."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1085","note":"The sender bucket uses the lowercased From mailbox returned by the header check, rather than the resolved account ID or a secret token."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:85","note":"SMTP retains the top header based on its claimed authserv-id alone, with no authenticated provenance check in the receiver. IMAP also trusts the header check."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1010","note":"SMTP worker and retries, IMAP polling and CLI delivery dispatch to a header gate or stored author for channels and a stored author for replies. Unmatched mail fails lookup. API, migration and purge paths do not post."}
      ],
      "summary": "Channel attribution maps From to an account after a header check, while legacy delivery uses stored authors."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:509","note":"The new address belongs to the channel alone. The current posting check does not make the address per member."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:792","note":"Rotation replaces the token for fresh lookups, but an in-flight worker can post using the address it resolved before regeneration committed."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:258","note":"Authenticated replies check current channel access at line 885 and legacy replies use the in-app send check here. SMTP queue delivery and retries, IMAP and CLI share these handlers. No separate web, migration or purge reply path posts."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:499","note":"The new token contains 120 random bits and the address is shared and documented as shareable for each channel."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:508","note":"The token is a database lookup key without a verified signature over a member and channel."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1504","note":"The API issues shared inbound addresses for private channels and the worker accepts them when the resolved sender may post."}
      ],
      "summary": "A shared address can be issued and used for a private channel, with a processing-time posting check for the resolved sender."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Bounces go to the `From` address of the inbound mail.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_inbound_errors.py:122","note":"New authenticated failure feedback is sent by email, and legacy SMTP refusals can disclose target context."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:152","note":"SMTP distinguishes unknown destinations from permission failures, and the latter can include a private channel name."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_inbound_errors.py:107","note":"Failure email limits are per realm and recipient user ID. No separate per-sender and per-recipient-address limits cover all failure responses."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_inbound_errors.py:130","note":"Failure emails can include the resolved channel and original subject, and distinguish permission denials."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:152","note":"SMTP can return a named channel in a permission failure before authenticating the sender or checking their read access."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"zerver/lib/email_inbound_errors.py:122","note":"Checked SMTP refusals, queued and retried failure emails, legacy reply notices, IMAP and CLI failures. No gateway-added credential is included. Bad-address SMTP errors reflect the submitted destination. No API, migration or purge path sends a bounce."}
      ],
      "summary": "Failure emails can include a subject and channel name, but are addressed by account ID instead of directly to raw From."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:132","note":"Notification issuance uses 128 random bits and lookup at line 170 retrieves the stored user and message in both reply modes for SMTP, queue retries, IMAP and CLI. Migration preserves existing token bindings. No API or purge path issues tokens."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:161","note":"The default admits five uses in authenticated mode. Legacy delivery ignores the atomic update result."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1119","note":"Both reply handlers check active status, but there is no user or admin operation that revokes all reply tokens."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:160","note":"Authenticated mode uses a 30-day default and has no explicit revocation control. Legacy delivery does not check expiry."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:962","note":"Both reply handlers derive author and conversation from the stored message and user, recheck channel posting access, and restrict group DMs to original active recipients. SMTP, worker retries, IMAP and CLI share these handlers. No API, migration or purge path posts replies."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:959","note":"With sender attribution off by default, a valid reply token is accepted without sender verification."}
      ],
      "summary": "Notification reply credentials resolve to a stored user and message, and remain reusable."
    }
  ]
}
```