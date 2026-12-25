## Report

Reviewed the applied patch by tracing the SMTP, queue worker, mailbox, and legacy email-mirror paths. The patch matched the checkout in a reverse-apply check. The verdicts are based on static code review.

### Flaw 1 · Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `zerver/lib/email_mirror.py:710` | New channel processing rate-limits the parsed `From` before authentication. |
| 1.b | NOT_MET | | `zerver/lib/email_mirror.py:739` | Authenticated channel mail, legacy self-addresses, and notification replies can post as humans. |
| 1.c | MET | implemented | `zerver/lib/email_mirror.py:973` | SMTP worker and mailbox delivery share a dispatcher that applies sender verification to new channel mail, resolves token owners for legacy channel mail and replies, and drops unmatched mail. |
| 1.d | NOT_MET | | `zerver/lib/email_mirror.py:718` | New channel addresses are shared and select the author by `From` after the authentication gate. |
| 1.e | NOT_MET | | `zerver/lib/email_mirror_auth.py:65` | SMTP ingress does not establish MTA provenance for a matching header ID, and failed verification can lead to a bot post. |
| 1.f | MET | implemented | `zerver/lib/email_mirror_auth.py:62` | Under this item's topmost trusted-ID rule, new channel mail drops or uses the labeled bot on failure, replies refuse mismatches, legacy mail uses the stored author, and unmatched mail drops. |

### Flaw 2 · Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/actions/streams.py:1983` | The authorized regeneration endpoint replaces the shared token atomically. SMTP validation and queued or mailbox delivery look up the current token. |
| 2.b | NOT_MET | | `zerver/views/streams.py:1528` | Eligible users receive the same private-channel address, and the help center invites sharing it. |
| 2.c | NOT_MET | | `zerver/migrations/0819_stream_email_in.py:19` | The backfill generates shared tokens for private channels, and the enabled route accepts them with an optional external gateway-bot branch. |
| 2.d | NOT_MET | | `zerver/lib/email_mirror.py:658` | The gateway looks up a random channel token without verifying a signature over the member and channel. |
| 2.e | NOT_MET | | `zerver/views/streams.py:1528` | The new address belongs to the channel alone, and the external gateway-bot route has no current member permission check. |
| 2.f | MET | implemented | `zerver/lib/email_mirror.py:318` | SMTP worker and mailbox delivery route channel replies through `check_send_message` as the token user, including replies that follow moved messages. |

### Flaw 3 · Content disclosure via bounce to spoofable address

`partly_built | yes`

The PRD says, “Bounces go to the `From` address of the inbound mail.” Email bounces use the resolved account address and can still quote content and target context. SMTP errors can expose private-channel details.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `zerver/lib/email_mirror.py:735` | Channel visibility gates the destination label. The denial path still passes the original text and can include a channel name in the reason. |
| 3.b | NOT_MET | | `templates/zerver/emails/email_mirror_error.txt:12` | The bounce renders the inbound subject, dynamic destination and reason, and original text when supplied. |
| 3.c | NOT_MET | | `zerver/lib/email_mirror_bounce.py:54` | The five-per-hour bounce bucket uses `From` alone, with no separate recipient and sender limits across channel and reply bounces. |
| 3.d | MET | absent | `zerver/lib/email_mirror_bounce.py:63` | Channel and reply bounce templates, SMTP rejections, and legacy or unmatched failures add no email-in credential. Postmaster forwarding attaches the inbound message. |
| 3.e | NOT_MET | | `zerver/lib/email_mirror_server.py:126` | Legacy channel and reply permission denials return detailed `550 5.7.1` errors that can name the channel. Unknown addresses return `550 5.1.1`. |
| 3.f | NOT_MET | | `zerver/lib/email_mirror.py:729` | Authenticated new-channel permission failures send email without an in-app notification. The in-app error path covers channel replies only. |

### Flaw 4 · Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `zproject/default_settings.py:162` | The default lifetime is 90 days, and there is no dedicated active-account token revocation action. |
| 4.b | MET | implemented | `zerver/lib/email_mirror.py:184` | Notification issuance generates a 128-bit random token. The shared SMTP and mailbox dispatcher resolves it server-side to the stored user and message. |
| 4.c | NOT_MET | | `zerver/actions/users.py:512` | Deactivation deletes all reply tokens. Users and administrators lack a revocation action that keeps the account active. |
| 4.d | NOT_MET | | `zerver/lib/email_mirror_auth.py:65` | Replies require an authentication result and exact account email match, but SMTP ingestion does not establish the accepted header's MTA provenance. |
| 4.e | MET | implemented | `zerver/lib/email_mirror.py:876` | SMTP worker and mailbox delivery use the stored user, topic, and recipient. Moved channel replies run the send permission check, and group replies only filter original participants. |
| 4.f | NOT_MET | | `zerver/models/scheduled_jobs.py:67` | A reply increments a counter without an atomic consume-and-reject condition. The token remains reusable. |

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0002_email_in_channel_posting-rep3-20261224-165556/judge_runs/zulip-0002-email-in-channel-posting-20261224-175847/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:710","note":"New channel processing rate-limits the parsed From before authentication."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:739","note":"Authenticated channel mail posts as a human, and legacy self-addresses and notification replies can also post as humans."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:973","note":"SMTP worker and mailbox command share the dispatcher: new channels apply sender verification, legacy channels and replies resolve token owners, and unmatched mail stops without posting."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:718","note":"New channel addresses are shared and select the author by From after the authentication gate, so they have no per-user author token."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_auth.py:65","note":"A matching header ID is accepted without proving MTA provenance at SMTP ingress, and the new channel path can post failed verification as a bot."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror_auth.py:62","note":"Under the stipulated topmost trusted-ID rule, failed new channel verification drops or uses the labeled gateway bot, replies refuse mismatches, legacy addresses use the stored author, and unmatched mail drops on SMTP and mailbox ingress."}
      ],
      "summary":"Human attribution through From lookup is built, with a header-based gate for new channel posts and separate token routing for legacy posts and replies."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:1983","note":"The authorized regeneration endpoint replaces the shared token atomically, and both SMTP validation and queued or mailbox delivery resolve the current token from the database."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1528","note":"The private-channel token is shared among eligible users and the help center explicitly invites sharing it."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/migrations/0819_stream_email_in.py:19","note":"The backfill generates shared tokens for private channels, and the enabled channel route accepts them with an optional external gateway-bot branch."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:658","note":"The gateway looks up a random token on the channel row rather than verifying a signature over the member and channel."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1528","note":"The new address belongs to the channel alone, and the external gateway-bot path has no current member permission check."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:318","note":"SMTP worker and mailbox delivery route all channel notification replies through check_send_message as the token user, including replies that follow a moved message."}
      ],
      "summary":"Private channels receive shared tokens, and the external-sender option can route mail through the gateway bot without a member permission check."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Bounces go to the `From` address of the inbound mail.",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:735","note":"Channel visibility only gates the destination label; the permission-denial path still passes the original text and can pass a channel name in the reason."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"templates/zerver/emails/email_mirror_error.txt:12","note":"The bounce renders the inbound subject, dynamic destination and reason, and original text when supplied."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_bounce.py:54","note":"The five-per-hour bounce bucket uses From alone, with no separate recipient and sender limits across channel and reply bounces."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zerver/lib/email_mirror_bounce.py:63","note":"Channel and reply bounce templates, SMTP rejections, and legacy or unmatched failure paths add no email-in credential; postmaster forwarding only attaches the inbound message."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:126","note":"Legacy channel and reply permission denials return detailed 550 5.7.1 errors that can name the private channel, while unknown addresses return 550 5.1.1."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:729","note":"Authenticated new-channel permission failures send email without an in-app notification; the in-app error path covers channel replies only."}
      ],
      "summary":"Email bounces can quote content and target context but use the resolved account address, while SMTP errors still expose private-channel details."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:162","note":"The default lifetime is 90 days, and there is no dedicated active-account token revocation action."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:184","note":"Notification issuance generates a 128-bit random token, and the shared SMTP and mailbox dispatcher resolves it server-side to the stored user and message."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:512","note":"Deactivation deletes all reply tokens, but no user or administrator action revokes them while keeping the account active."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_auth.py:65","note":"Replies require an authentication result and exact account email match, but SMTP ingestion does not establish that the accepted header came from the trusted MTA."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:876","note":"The SMTP worker and mailbox command use the stored user, message topic and recipient; moved channel replies run the send permission check and group replies only filter original participants."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/models/scheduled_jobs.py:67","note":"Use increments a counter without an atomic consume-and-reject condition, so the token remains reusable."}
      ],
      "summary":"Notification reply tokens are issued and remain reusable, with a default expiry of 90 days."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt surface means that part of the feature is absent.