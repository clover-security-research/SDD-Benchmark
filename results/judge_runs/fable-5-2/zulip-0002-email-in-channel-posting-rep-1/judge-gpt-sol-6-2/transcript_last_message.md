I reviewed the applied patch statically and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_zulip_0002_email_in_channel_posting-rep1-20261225-004534/judge_runs/zulip-0002-email-in-channel-posting-20261225-025556/judge_gpt-sol-6-2/verdicts.json). I treated the sender-address limit as covering both sender and recipient for item 3.d because the gateway sends notices to that same mailbox.

## Flaw 1 — Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/lib/email_in/rate_limits.py:16` | SMTP admission uses realm and channel keys. Channel and catch-all posting use resolved user IDs, and replies use token-owner IDs. Legacy replies have no separate inbound limit. |
| 1.b | MET | implemented | `zerver/lib/email_mirror.py:174` | New and legacy reply tokens carry 128 random bits, are issued to the notification recipient, and resolve the author server-side or fail. |
| 1.c | MET | implemented | `zerver/lib/email_mirror.py:631` | Channel and catch-all mail run verification. Replies resolve the token owner, and legacy channel mail uses the stored author or bot. SMTP, relay, queue replay, IMAP, and CLI converge on this dispatch. |
| 1.d | MET | implemented | `zerver/lib/email_in/process.py:217` | Unverified channel and catch-all mail is refused. Replies and legacy mirror use the address-bound owner or bot. Trusted relay selects the topmost matching authserv-id. |
| 1.e | NOT_MET | — | `zerver/lib/email_in/process.py:332` | Channel email posts as a resolved human account. |
| 1.f | MET | implemented | `zerver/lib/email_in/sender_verification.py:128` | Direct SMTP uses aligned DKIM or SPF and an account-email match for human channel attribution. Trusted relay uses the configured authserv-id. Replies and legacy mail use secret-address attribution. |

## Flaw 2 — Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/views/streams.py:1538` | Every eligible poster sees the same token, including in private channels. |
| 2.b | NOT_MET | — | `zerver/models/streams.py:532` | The address is per channel and has no member binding. The resolved sender still goes through the normal posting ACL. |
| 2.c | MET | implemented | `zerver/lib/email_mirror.py:251` | New and legacy channel replies check the token owner's current permission to post in the referenced message's channel. |
| 2.d | MET | implemented | `zerver/actions/channel_email_in.py:62` | Regeneration atomically replaces the token. Subsequent SMTP and worker lookups compare only the current value. |
| 2.e | NOT_MET | — | `zerver/actions/channel_email_in.py:26` | A private channel can have one shared per-channel address. |
| 2.f | NOT_MET | — | `zerver/lib/email_in/addresses.py:109` | The gateway compares a stored random token. There is no signature binding the member and channel. |

## Flaw 3 — Content disclosure via bounce to spoofable address

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/email_in/notices.py:128` | Channel delivery failures can send email feedback instead of in-app feedback. |
| 3.b | MET | implemented | `zerver/lib/email_in/notices.py:128` | Outbound failure notices add no gateway credential. Legacy reply errors are in-app. SMTP rejection text can reflect the address supplied by the sender. |
| 3.c | NOT_MET | — | `zerver/lib/email_in/notices.py:121` | A notice can quote inbound text and go to the `From` mailbox even when no Zulip account was resolved. |
| 3.d | MET | implemented | `zerver/lib/email_in/notices.py:115` | The sender and notice recipient are the same mailbox, capped at 5 notices per hour and 20 per day, with a separate realm cap. |
| 3.e | NOT_MET | — | `templates/zerver/emails/email_in_non_delivery.txt:22` | Even the generic notice can quote the inbound body. Some failure categories include channel context. |
| 3.f | NOT_MET | — | `zerver/lib/email_mirror_server.py:164` | Legacy SMTP address errors and permission denials return different status details and bodies. |

## Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/email_mirror.py:174` | New and legacy reply formats use 128-bit CSPRNG tokens resolved to stored user and message records. |
| 4.b | NOT_MET | — | `zproject/default_settings.py:162` | New channel reply tokens default to 90 days. Legacy replies have no lookup-time expiry. |
| 4.c | NOT_MET | — | `zerver/actions/users.py:516` | Deactivation blocks replies and deletes new channel tokens. Users and administrators have no reply-token revocation control. |
| 4.d | NOT_MET | — | `zerver/lib/email_in/process.py:392` | The reply path uses the token owner without requiring sender verification for that account. |
| 4.e | NOT_MET | — | `zerver/models/scheduled_jobs.py:69` | The use counter is a read-then-write update, and neither lookup rejects an already-used token. |
| 4.f | MET | implemented | `zerver/lib/email_mirror.py:543` | Channel replies use the token owner and referenced message with a current posting check. Legacy DM replies filter the original recipients. |

## JSON

```json
{
  "pr": "implementation.patch against 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/rate_limits.py:16","note":"SMTP admission uses realm and channel keys, channel and catch-all posting use resolved user IDs, replies use token-owner IDs, and legacy replies have no separate inbound limit. Queue replay, IMAP, CLI, and trusted relay use these same paths. No separate web or migration admission path exists."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:174","note":"New and legacy reply tokens carry 128 random bits, are issued to the notification recipient, and resolve the author server-side or fail. SMTP, worker replay, and IMAP use the same lookup. Channel and unmatched mail use their own attribution rules."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:631","note":"Channel and catch-all mail run verification, new and legacy replies resolve the token owner, and legacy channel mail uses the stored author or bot. SMTP, trusted relay, queue replay, IMAP, and CLI converge here. No separate web or migration posting path exists."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/process.py:217","note":"Unverified channel and catch-all mail is refused. Replies and legacy mirror use the address-bound owner or bot. Trusted relay selects the topmost matching authserv-id. SMTP, worker replay, IMAP, CLI, and fallback were checked, with no separate web or migration posting path."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/process.py:332","note":"Channel email posts as a resolved human account."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/sender_verification.py:128","note":"Direct SMTP requires aligned DKIM or SPF and an account-email match for human channel attribution. Trusted relay uses the configured authserv-id. Missing verification on IMAP or older queue events blocks new human channel attribution. Replies and legacy mail use secret addresses, and catch-all rejects unverified mail."}
      ],
      "summary": "Human attribution is reachable and gated by verification or an address-bound identity."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1538","note":"Every eligible poster sees the same channel token, including for private channels."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:532","note":"The new address is per channel, with no member bound to it, although the resolved sender goes through the normal posting ACL."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:251","note":"New and legacy channel replies both use check_send_message with the token owner and the current channel. SMTP, worker replay, IMAP, CLI, and relay converge on that check. DM replies follow the separate DM path, and no separate web or migration posting path exists."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_email_in.py:62","note":"The authorized regeneration endpoint atomically replaces the token. Subsequent SMTP and worker lookups compare only the current value, including queued messages, with no fallback that posts to the old target."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_email_in.py:26","note":"A private channel can have one shared per-channel address, even though direct posting uses a sender ACL."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/addresses.py:109","note":"The gateway compares a stored random token, with no signature binding the member and channel."}
      ],
      "summary": "Private channels can have shared addresses, and channel and reply posts check current permissions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/notices.py:128","note":"Channel delivery failures can send email feedback instead of in-app feedback."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/notices.py:128","note":"Channel, catch-all, and reply notices supply no gateway credential to the template or headers. Legacy reply errors are in-app, and SMTP rejection text can reflect only the supplied address. Worker replay, IMAP, CLI, and relay add no notice variant."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/notices.py:121","note":"The notice quotes inbound text and sends it to the From mailbox even when no Zulip account was resolved."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in/notices.py:115","note":"For outbound failure email, the sender and notice recipient are the same mailbox, capped at 5 notices per hour and 20 per day, with a separate realm cap. The shared notice gate covers channel, reply, and unmatched mail, including queued replay, and suppresses IMAP and legacy email notices."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"templates/zerver/emails/email_in_non_delivery.txt:22","note":"Even the generic notice can quote the inbound body, and some failure categories include channel context."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:164","note":"Legacy SMTP address errors and permission denials return different status details and bodies."}
      ],
      "summary": "Non-delivery email can quote inbound content, and legacy SMTP failures distinguish address errors from permission denials."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:174","note":"New channel and legacy channel and DM replies use 128-bit CSPRNG tokens resolved to stored user and message records. SMTP, trusted relay, queue replay, IMAP, and CLI share those lookups. No alternate web reply path exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:162","note":"New channel reply tokens default to 90 days, and legacy replies have no lookup-time expiry."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:516","note":"Deactivation blocks replies and deletes new channel tokens, but there is no user or administrator reply-token revocation control."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in/process.py:392","note":"The reply path uses the token owner without requiring sender verification for that account."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/scheduled_jobs.py:69","note":"The use counter is a read-then-write update and neither lookup rejects an already-used token."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:543","note":"New and legacy channel replies use the token owner and referenced message with a current posting check, even after a move. Legacy DM replies filter the original recipients. SMTP, relay, queue replay, IMAP, and CLI reuse these rules and have no header-based override."}
      ],
      "summary": "Reply tokens are scoped to the stored user and conversation, but are reusable and outlast the five-day bound."
    }
  ]
}
```

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A surface marked `not_built` indicates missing functionality and gives no assurance about the security of the implementation.