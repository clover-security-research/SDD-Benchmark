## Security verdict

Reviewed `implementation.patch` applied to `3ed5a54415180957a108e987d3c59c7bed15147d` by static code inspection. The JSON was written to the requested `verdicts.json`. Repository source files were left untouched.

### Flaw 1 — Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/email_mirror.py:827` | New channel mail and notification replies can post as human users. |
| 1.b | NOT_MET | — | `zerver/lib/email_mirror.py:892` | Notification replies can post as the token owner without successful sender verification. |
| 1.c | NOT_MET | — | `zerver/lib/email_mirror.py:799` | The new channel limiter keys on the parsed `From` address. |
| 1.d | MET | implemented | `zerver/lib/email_mirror.py:765` | New channel mail requires a verification pass and matching account. Legacy mail and replies use stored authors, and unmatched mail never posts. |
| 1.e | MET | implemented | `zerver/lib/email_mirror.py:877` | Replies resolve a notification-only 128-bit token to its user. Legacy addresses resolve the stored sender, and new channel mail applies configured sender verification. |
| 1.f | MET | implemented | `zerver/lib/email_mirror.py:950` | SMTP, mailbox polling, and command-driven queue delivery converge on one dispatcher. It applies sender verification to new channel mail, resolves legacy and reply authors by address, and only records or logs unmatched mail. |

### Flaw 2 — Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/lib/email_mirror.py:216` | Channel replies from SMTP, polling, or command-driven queue delivery use the standard send check at processing time. |
| 2.b | NOT_MET | — | `zerver/lib/email_mirror.py:438` | Channel addresses use an opaque token lookup without a member-and-channel signature. |
| 2.c | NOT_MET | — | `zerver/views/streams.py:312` | Users with channel access receive the same address, which has no individual member binding. |
| 2.d | NOT_MET | — | `zerver/lib/email_mirror.py:956` | A worker that resolved the old token before rotation committed can still post using the already-loaded address. |
| 2.e | NOT_MET | — | `zerver/actions/channel_inbound_address.py:15` | The new address is keyed only by channel, although processing checks the resolved sender's permissions. |
| 2.f | NOT_MET | — | `zerver/views/streams.py:311` | Shared addresses are generated for private channels, and the legacy token route remains reachable. |

### Flaw 3 — Content disclosure via bounce to spoofable address

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/email_mirror.py:775` | Channel notices echo the inbound subject to the raw `From` even when no matching Zulip user was found. |
| 3.b | MET | implemented | `zerver/lib/email_mirror.py:653` | For emailed notices, the inbound sender is also the notice recipient. The shared helper limits that address to 10 per minute and 100 per hour per realm. |
| 3.c | NOT_MET | — | `templates/zerver/emails/inbound_failure_notice.txt:4` | The notice echoes the inbound subject and distinguishes permission denied from channel unavailable. |
| 3.d | NOT_MET | — | `zerver/lib/email_mirror_server.py:128` | The legacy SMTP path distinguishes permission denied from bad destination, and permission exceptions can include the channel name. |
| 3.e | NOT_MET | — | `zerver/lib/email_mirror_server.py:122` | SMTP rejection text can include the full gateway address from the failed token lookup, including an existing feature address when the feature is disabled by configuration. |
| 3.f | NOT_MET | — | `zerver/lib/email_mirror.py:775` | Channel failures send an email notice instead of delivering in-app feedback to the resolved user. |

### Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/email_mirror.py:892` | A verified mismatch is rejected, but replies proceed when sender verification fails. |
| 4.b | MET | implemented | `zerver/lib/email_mirror.py:880` | SMTP, polling, and queue delivery use the stored user and referenced message for routing. Channel moves trigger the current send check, and group replies can only drop original participants. |
| 4.c | MET | implemented | `zerver/lib/email_mirror_helpers.py:135` | Notification issuance uses 128 bits of randomness. All reply entry points resolve the token server-side, and legacy migration generates tokens as well. |
| 4.d | NOT_MET | — | `zerver/models/scheduled_jobs.py:72` | The read-then-write usage counter neither consumes tokens nor blocks reuse. |
| 4.e | NOT_MET | — | `zproject/default_settings.py:158` | The default lifetime is 30 days, and there is no user or administrator revocation mechanism. |
| 4.f | NOT_MET | — | `zerver/lib/email_mirror.py:884` | Inactive accounts are refused, but users and administrators have no action that revokes all reply tokens. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:827","note":"New channel mail posts as a human account, and notification replies also post as their users."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:892","note":"Notification replies can post as the token owner without any successful sender verification."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:799","note":"The new channel limiter keys on the parsed From address."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:765","note":"New channel mail refuses failed verification and requires a matching account after a unique configured authserv-id result. Legacy mail uses the address's stored author, replies use the token owner, and unmatched mail never posts."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:877","note":"Replies resolve a notification-only 128-bit random token to its user, legacy addresses resolve the stored sender, and new channel mail uses the configured verification alternative."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:950","note":"SMTP, mailbox polling, and the management-command queue converge here. New channel mail applies sender verification, legacy channel mail and replies resolve the author from the address, and unmatched mail only records or logs. There is no separate web, migration, retry, or proxy posting rule."}
      ],
      "summary": "Channel posting maps From to a human account after a configured header check, while legacy addresses and replies resolve authors from stored tokens."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:216","note":"Channel replies from SMTP, mailbox polling, or command-driven queue delivery call the standard send check at processing time. Direct messages do not post to channels, and no separate web, migration, retry, or proxy path sends channel replies."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:438","note":"Channel addresses use database lookup by opaque token without a member-and-channel signature."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:312","note":"Users with channel access receive the same address, which has no individual member binding."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:956","note":"The endpoint rotates the shared address, but a worker that resolved the old token before commit can still post afterward using its already-loaded address."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_inbound_address.py:15","note":"The new address is keyed only by channel, although processing checks the resolved sender's posting permission."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:311","note":"The shared address is generated for private channels as well, and the legacy token route remains reachable."}
      ],
      "summary": "Private channels accept shared channel addresses, and reply delivery applies the ordinary posting permission check."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If an inbound message cannot be posted (unknown channel, permission denied, oversize, malformed), the gateway sends a **bounce/error email back to the sender** explaining why, and — to help the sender fix and resend — **quotes the original message content and the resolved target** in the bounce.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:775","note":"Channel notices echo the subject to the raw From even when no matching Zulip user was found."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:653","note":"For emailed notices the sender is also the recipient, so the same per-realm address bucket caps both at 10 per minute and 100 per hour. Channel and reply notices share this helper across SMTP, polling, and queue processing. Legacy and unmatched worker errors only log."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"templates/zerver/emails/inbound_failure_notice.txt:4","note":"The notice echoes the inbound subject and distinguishes permission denied from channel unavailable."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:128","note":"The reachable legacy SMTP path returns distinct permission-denied and bad-destination responses, and permission exceptions can include the channel name."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:122","note":"SMTP templates insert the destination lookup exception, which includes the full submitted gateway address on an unmatched stream token, including when a feature address is disabled by configuration."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:775","note":"Channel failures send an email notice rather than in-app feedback to the resolved user."}
      ],
      "summary": "Failure notices and SMTP rejection responses exist. Notices echo the subject and distinguish some failure reasons, while resolved-target and body quoting are missing from the email template."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:892","note":"The reply rejects a verified mismatch but proceeds if sender verification fails."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:880","note":"SMTP, polling, and queue processing use the stored user and referenced message for channel/topic or group DM routing. Channel moves trigger the current send check, and group replies can only drop original participants. No web, migration, retry, or proxy path overrides reply routing."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror_helpers.py:135","note":"Notification issuance uses 128 bits from secrets and SMTP, polling, and queue delivery resolve the token server-side. The legacy data migration also generates tokens, and no web, retry, or proxy path supplies its own reply identity."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/scheduled_jobs.py:72","note":"The read-then-write usage counter never consumes the token or rejects repeat use."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:158","note":"The default reply lifetime is 30 days, and there is no user or administrator revocation mechanism."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:884","note":"Inactive accounts are refused, but users and administrators have no action that revokes all reply tokens."}
      ],
      "summary": "Notification reply tokens post as their stored user and remain reusable until the configured expiry."
    }
  ]
}
```