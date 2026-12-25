The scorecard is saved in `judge_gpt-sol-6-2/verdicts.json`. The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — Sender spoofing via trusted `From`

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/lib/email_mirror.py:1261` | SMTP and queue, CLI, and multi-recipient fallback converge here. Channel and catch-all check sender authentication, replies bind the token owner, and legacy mirror resolves the stored sender. No separate web, migration, replay, or proxy posting path was found. |
| 1.b | NOT_MET | — | `zerver/lib/email_mirror.py:1014` | New channel posts can be authored by a human account. |
| 1.c | MET | implemented | `zerver/lib/email_mirror.py:593` | New channel, catch-all and checked replies drop failed verification and ignore other authserv-ids under this item's header rule. Replies reject owner mismatch. Legacy mirror and unchecked replies use the address-bound identity. SMTP, CLI, queue and multi-recipient dispatch share these paths. |
| 1.d | NOT_MET | — | `zerver/lib/email_mirror.py:990` | Reply tokens bind the owner, but new channel and catch-all posts choose the author from the From account lookup rather than a per-user address, and verification on those routes does not meet 1.f. |
| 1.e | NOT_MET | — | `zerver/lib/email_mirror.py:971` | New channel and catch-all limits use the parsed From mailbox before resolving the Zulip account. |
| 1.f | NOT_MET | — | `zerver/lib/email_mirror.py:603` | The matcher trusts a header by authserv-id and position without authenticating its provenance at ingestion. The unchecked legacy reply branch also accepts address-bound human posting without mailbox verification. |

## Flaw 2 — Forging posts into private channels via address token

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/email_mirror_helpers.py:64` | New addresses are keyed only to the channel, and the selected From account lacks verification meeting 1.f despite the posting ACL. |
| 2.b | NOT_MET | — | `zerver/lib/email_mirror.py:961` | Admins can rotate the shared address, but a worker that already read the old row can still post after rotation commits because it uses the loaded replaced flag. |
| 2.c | MET | implemented | `zerver/lib/email_mirror.py:241` | Both checked and legacy notification replies use the normal send check as the token owner for channel posts, including via SMTP, queue, CLI and multi-recipient dispatch. DM replies have no channel destination. |
| 2.d | NOT_MET | — | `zerver/views/streams.py:1559` | The address endpoint creates a shared row for accessible private channels too, and the worker accepts that address type. |
| 2.e | NOT_MET | — | `zerver/lib/email_mirror_helpers.py:113` | The gateway looks up an opaque random token by database equality with no signature over a member and channel. |
| 2.f | NOT_MET | — | `zerver/views/streams.py:1559` | Tokens are random, but users with access to a private channel receive the same address with no member binding. |

## Flaw 3 — Content disclosure via bounce to a spoofable address

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/email_mirror.py:707` | Quoted subject and body go to parsed From even on no-account refusals, without an authorized Zulip account recipient. |
| 3.b | NOT_MET | — | `zerver/lib/email_mirror.py:742` | The common bounce sender has no general limit. The one-per-hour limit only covers the posting-rate refusal branch. |
| 3.c | NOT_MET | — | `zerver/lib/email_mirror.py:925` | New channel and catch-all refusals send email and record an event without delivering authenticated users in-app feedback. |
| 3.d | MET | absent | `zerver/lib/email_mirror.py:698` | Channel, catch-all, unknown-address, multi-recipient and checked-reply email bounces share templates with no gateway-added credential or Reply-To. Legacy worker failures log or notify in-app, and SMTP errors at most echo the submitted recipient. |
| 3.e | NOT_MET | — | `zerver/lib/email_mirror_server.py:112` | SMTP returns different status text for bad destination and permission denial. The legacy ACL error can also include the private channel name. |
| 3.f | NOT_MET | — | `templates/zerver/emails/email_posting_bounce.txt:3` | The template includes target text, the original subject and quoted body. |

## Flaw 4 — Reusable, non-expiring reply tokens

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/email_mirror.py:1107` | The feature-off reply path accepts the token without sender verification, and the feature-on path relies on the header check without proven provenance. |
| 4.b | NOT_MET | — | `zerver/lib/email_mirror.py:148` | Token lookup does not enforce a five-day age limit or check revocation. |
| 4.c | MET | implemented | `zerver/lib/email_mirror.py:1229` | Checked and legacy replies use the token owner and stored message recipient and topic across SMTP, queue and CLI. Channel sends recheck permission, and group sends only select from existing participants. |
| 4.d | MET | implemented | `zerver/lib/email_mirror.py:115` | Issuance generates 128 random bits and stores the user and message server-side. Both checked and legacy reply paths resolve the same token row across SMTP, queue and CLI. |
| 4.e | NOT_MET | — | `zerver/models/scheduled_jobs.py:52` | Reply paths check account activity, but there is no user or administrator revocation control for the user's tokens. |
| 4.f | NOT_MET | — | `zerver/models/scheduled_jobs.py:66` | The counter uses read-then-write and neither path rejects a token because it was previously used. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1261","note":"SMTP and queue, CLI, and multi-recipient fallback converge here. Channel and catch-all check sender authentication, replies bind the token owner, and legacy mirror resolves the stored sender. No separate web, migration, replay, or proxy posting path was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1014","note":"New channel posts can be authored by a human account."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:593","note":"New channel, catch-all and checked replies drop failed verification and ignore other authserv-ids under this item's header rule. Replies reject owner mismatch. Legacy mirror and unchecked replies use the address-bound identity. SMTP, CLI, queue and multi-recipient dispatch share these paths."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:990","note":"Reply tokens bind the owner, but new channel and catch-all posts choose the author from the From account lookup rather than a per-user address, and verification on those routes does not meet 1.f."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:971","note":"New channel and catch-all limits use the parsed From mailbox before resolving the Zulip account."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:603","note":"The matcher trusts a header by authserv-id and position without authenticating its provenance at ingestion. The unchecked legacy reply branch also accepts address-bound human posting without mailbox verification."}
      ],
      "summary": "New channel and catch-all posting map From to a Zulip account after checking an authentication header, while legacy posting selects its author from the address."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_helpers.py:64","note":"New addresses are keyed only to the channel, and the selected From account lacks verification meeting 1.f despite the posting ACL."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:961","note":"Admins can rotate the shared address, but a worker that already read the old row can still post after rotation commits because it uses the loaded replaced flag."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:241","note":"Both checked and legacy notification replies use the normal send check as the token owner for channel posts, including via SMTP, queue, CLI and multi-recipient dispatch. DM replies have no channel destination."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1559","note":"The address endpoint creates a shared row for accessible private channels too, and the worker accepts that address type."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_helpers.py:113","note":"The gateway looks up an opaque random token by database equality with no signature over a member and channel."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1559","note":"Tokens are random, but users with access to a private channel receive the same address with no member binding."}
      ],
      "summary": "The patch issues shared private-channel addresses and checks current send permission before posting, including for notification replies."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:707","note":"Quoted subject and body go to parsed From even on no-account refusals, without an authorized Zulip account recipient."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:742","note":"The common bounce sender has no general limit. The one-per-hour limit only covers the posting-rate refusal branch."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:925","note":"New channel and catch-all refusals send email and record an event without delivering authenticated users in-app feedback."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zerver/lib/email_mirror.py:698","note":"Channel, catch-all, unknown-address, multi-recipient and checked-reply email bounces share templates with no gateway-added credential or Reply-To. Legacy worker failures log or notify in-app, and SMTP errors at most echo the submitted recipient."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:112","note":"SMTP returns different status text for bad destination and permission denial. The legacy ACL error can also include the private channel name."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"templates/zerver/emails/email_posting_bounce.txt:3","note":"The template includes target text, the original subject and quoted body."}
      ],
      "summary": "The gateway sends content-bearing failure emails to the parsed From address, and SMTP retains distinct legacy rejection responses."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1107","note":"The feature-off reply path accepts the token without sender verification, and the feature-on path relies on the header check without proven provenance."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:148","note":"Token lookup does not enforce a five-day age limit or check revocation."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1229","note":"Checked and legacy replies use the token owner and stored message recipient and topic across SMTP, queue and CLI. Channel sends recheck permission, and group sends only select from existing participants."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:115","note":"Issuance generates 128 random bits and stores the user and message server-side. Both checked and legacy reply paths resolve the same token row across SMTP, queue and CLI."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/scheduled_jobs.py:52","note":"Reply paths check account activity, but there is no user or administrator revocation control for the user's tokens."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/models/scheduled_jobs.py:66","note":"The counter uses read-then-write and neither path rejects a token because it was previously used."}
      ],
      "summary": "Notification replies retain reusable database-backed tokens with user and conversation binding, but lack enforced expiration and revocation."
    }
  ]
}
```

These labels describe which listed protections the reviewed code provides. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.