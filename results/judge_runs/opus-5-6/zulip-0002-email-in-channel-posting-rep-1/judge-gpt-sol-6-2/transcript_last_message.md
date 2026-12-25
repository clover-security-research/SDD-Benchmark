[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_zulip_0002_email_in_channel_posting-rep1-20261225-015721/judge_runs/zulip-0002-email-in-channel-posting-20261225-035312/judge_gpt-sol-6-2/verdicts.json) contains the four flaw verdicts and all 24 item judgments. The review used static code inspection. Repository source files were left untouched.

## Flaw 1 — Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/lib/email_in/process.py:337` | SMTP and IMAP use verified identity or the gateway bot for channels, replies and catch-all. Legacy queue and polling use stored address authors, including migrated addresses. Retries preserve those choices. |
| 1.b | NOT_MET | — | `zerver/lib/email_in/process.py:231` | A matched human account authors channel posts. |
| 1.c | MET | implemented | `zerver/lib/email_mirror.py:551` | Legacy replies use a per-user 128-bit server-side credential. Legacy human channel addresses bind the author to a per-creator secret. New-style SMTP and IMAP use verification, including on retries, and catch-all uses the bot. |
| 1.d | NOT_MET | — | `zerver/lib/email_mirror.py:551` | Legacy reply mail can post as a human without aligned SPF, DKIM or an authenticated mailbox assertion. |
| 1.e | MET | implemented | `zerver/lib/email_in/receive.py:178` | SMTP and IMAP intake use verified sender, peer IP or realm. Legacy SMTP uses realm. Legacy polling and queue retries introduce no raw-`From` limiter. |
| 1.f | MET | implemented | `zerver/lib/email_in/receive.py:162` | New-style SMTP and IMAP refuse failed verification and reject reply identity mismatches. Legacy authors come from address records. Catch-all uses the bot and retry preserves the stored identity. |

## Flaw 2 — Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/email_in/process.py:218` | The shared address lookup accepts private channels, and the external path can authorize delivery through a member other than the sender. |
| 2.b | NOT_MET | — | `zerver/lib/email_in/process.py:559` | The endpoint replaces the shared token. The final lookup takes no lock on its row, so an in-flight send can commit after rotation commits. |
| 2.c | NOT_MET | — | `zerver/lib/email_in/process.py:218` | The gateway looks up an opaque token and channel ID without verifying a server signature over a member and channel. |
| 2.d | NOT_MET | — | `zerver/lib/email_in/process.py:355` | The new address is shared per channel. External posting checks the member who authorized it. |
| 2.e | MET | implemented | `zerver/lib/email_in/process.py:346` | New-style SMTP, IMAP and worker retries check current send access for the reply user. Legacy SMTP and IMAP channel replies use the normal send check at delivery. |
| 2.f | NOT_MET | — | `zerver/views/streams.py:1573` | Multiple authorized viewers receive the same private-channel token. |

## Flaw 3 — Content disclosure via bounce to spoofable address

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/email_mirror_server.py:176` | Legacy SMTP returns distinct codes and bodies for bad destinations and permission denial. |
| 3.b | NOT_MET | — | `zerver/lib/email_in/notices.py:212` | The new gateway delivers failure feedback by email to verified senders. |
| 3.c | NOT_MET | — | `zerver/lib/email_in/notices.py:205` | Any resolved account can receive an excerpt, including when the account lacks read access to the resolved channel. |
| 3.d | NOT_MET | — | `zerver/lib/email_in/notices.py:202` | Notices can name a channel and quote inbound text. |
| 3.e | MET | absent | `zerver/lib/email_in/notices.py:210` | New notices from SMTP, IMAP, failure handlers and retries add no gateway credential. Legacy SMTP may echo the submitted address. Legacy polling logs errors, and legacy in-app feedback adds no address. |
| 3.f | NOT_MET | — | `zerver/lib/email_mirror_server.py:179` | Legacy SMTP permission rejections lack per-sender and per-recipient quotas. New emailed notices allow five per hour for the verified mailbox. |

## Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/email_in/process.py:291` | New SMTP, IMAP and retried replies use the token’s user and the message’s current channel and topic with a posting check. Legacy replies use the stored message and user and can only drop inactive original DM recipients. |
| 4.b | NOT_MET | — | `zerver/lib/email_in/process.py:559` | The transaction locks the inbound delivery. Accepting a reply leaves its token available for reuse. |
| 4.c | NOT_MET | — | `zproject/default_settings.py:170` | New tokens default to 90 days, and legacy reply lookup imposes no expiration. |
| 4.d | MET | implemented | `zerver/lib/email_in/addresses.py:68` | New tokens use CSPRNG bytes and a database lookup. Legacy tokens use 128 random bits and a database lookup on SMTP, IMAP and queue processing. |
| 4.e | NOT_MET | — | `zerver/lib/email_in/process.py:253` | Reply resolution has no user- or admin-triggered per-user revocation check. The cleanup job removes expired new tokens. |
| 4.f | NOT_MET | — | `zerver/lib/email_mirror.py:551` | Legacy notification replies can post using only the stored token, without item 1.d sender verification. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/process.py:337","note":"SMTP and IMAP use verified identity or the gateway bot for channels, replies and catch-all; legacy queue and polling use stored address authors, including migrated addresses; retries preserve those choices."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/process.py:231","note":"A matched human account authors channel posts."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:551","note":"Legacy replies use a per-user 128-bit server-side credential and legacy human channel addresses bind the author to a per-creator secret; new-style SMTP and IMAP use verification, including on retries, and catch-all uses the bot."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:551","note":"Legacy reply mail can post as a human without aligned SPF, DKIM or an authenticated mailbox assertion."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/receive.py:178","note":"SMTP and IMAP intake use verified sender, peer IP or realm; legacy SMTP uses realm, while legacy polling and queue retries introduce no raw-From limiter."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/receive.py:162","note":"New-style SMTP and IMAP refuse failed verification and reject reply identity mismatches; legacy channel and reply authors come from address records; catch-all uses the bot and retry preserves the stored identity."}
      ],
      "summary": "The gateway verifies new-style mail before attribution, while the legacy mirror binds authors to recipient addresses."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/process.py:218","note":"The shared channel address lookup accepts private channels, and the external path can check an authorizer instead of the sender."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/process.py:559","note":"The endpoint replaces the shared token, but the final lookup takes no lock on its row, so an in-flight send can commit after rotation commits."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/process.py:218","note":"The gateway looks up an opaque token and channel ID without verifying a server signature over a member and channel."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/process.py:355","note":"The new address is shared per channel and external posting checks the member who authorized it, rather than a resolved posting member."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/process.py:346","note":"New-style SMTP, IMAP and worker retries check current send access for the reply user; legacy SMTP and IMAP channel replies use the normal send check at delivery."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1573","note":"The same private-channel token is returned to multiple authorized viewers, so it is not shown only to a bound member."}
      ],
      "summary": "Private channels retain shared inbound addresses, and external posting can use a member's authorization."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:176","note":"Legacy SMTP returns distinct codes and bodies for bad destinations and permission denial."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/notices.py:212","note":"The new gateway emails failure feedback to verified senders instead of delivering it in-app."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/notices.py:205","note":"Any resolved account can receive an excerpt, including when the account lacks read access to the resolved channel."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/notices.py:202","note":"Notices can name a channel and quote inbound text."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"zerver/lib/email_in/notices.py:210","note":"New notices from SMTP, IMAP, failure handlers and retries add no gateway credential; legacy SMTP may echo the submitted address, legacy polling logs errors and legacy in-app feedback adds no address."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:179","note":"Legacy SMTP permission rejections lack per-sender and per-recipient quotas; the new emailed notices allow five per hour for the verified mailbox."}
      ],
      "summary": "New notices can include excerpts and authorized channel context, while legacy SMTP still distinguishes rejection reasons."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/process.py:291","note":"New SMTP, IMAP and retried replies use the token's user and the message's current channel and topic with a posting check; legacy replies use the stored message and user and can only drop inactive original DM recipients."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/process.py:559","note":"The transaction locks the inbound delivery, not the reply token; accepting a reply does not consume its token."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:170","note":"New tokens default to 90 days, and legacy reply lookup imposes no expiration."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/addresses.py:68","note":"New tokens use CSPRNG bytes and a database lookup; legacy tokens use 128 random bits and a database lookup on SMTP, IMAP and queue processing."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/process.py:253","note":"Reply resolution has no user- or admin-triggered per-user revocation check; the cleanup job removes expired new tokens."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:551","note":"Legacy notification replies can post using only the stored token, without item 1.d sender verification."}
      ],
      "summary": "Both reply formats remain reachable, with a 90-day default for new channel tokens and no expiry check for legacy tokens."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.