## Report

### Flaw 1. Sender spoofing via trusted `From`

`built | null`

Human attribution is built for channel and catch-all mail, and the reply path attributes posts to the stored user.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/email_mirror.py:1230` | The inbound limiter keys on the lowercased `From` mailbox. |
| 1.b | MET | implemented | `zerver/lib/email_mirror.py:696` | SMTP worker, mailbox polling, legacy and current channel and reply addresses, and catch-all all require a passing configured authserv-id result. Unrelated IDs are ignored, ambiguous trusted headers fail, and replies require a mailbox match. No alternate API, migration, retry, or proxy posting path was found. |
| 1.c | NOT_MET | — | `zerver/lib/email_mirror.py:810` | The reply token binds its owner, but shared channel and catch-all paths select authors by `From` without a complete alternate verification control. |
| 1.d | NOT_MET | — | `zerver/lib/email_mirror.py:915` | Channel posts use the resolved human account. |
| 1.e | MET | implemented | `zerver/lib/email_mirror.py:666` | SMTP worker, mailbox polling, legacy and current channel and reply addresses, and catch-all all run an authentication gate before posting. Replies also resolve a stored owner. No alternate API, migration, retry, or proxy posting path was found. |
| 1.f | NOT_MET | — | `zerver/lib/email_inbound_auth.py:104` | The SMTP sanitizer retains headers solely by authserv-id, without establishing that the trusted MTA supplied them. Mailbox polling also relies on header contents. |

### Flaw 2. Forging posts into private channels via address token

`built | null`

Private channels have shared addresses and inbound processing checks the resolved account’s posting permission.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/email_mirror.py:523` | Channel routing uses a database token lookup without verifying a signature binding a member and channel. |
| 2.b | NOT_MET | — | `zerver/lib/email_mirror_helpers.py:69` | The new address is shared by the channel and has no member binding. |
| 2.c | NOT_MET | — | `zerver/views/streams.py:1555` | Realm admins can rotate the shared address. Users have no rotation operation for their existing per-user addresses. |
| 2.d | NOT_MET | — | `zerver/views/streams.py:1518` | Address generation returns the shared token for private channels too. |
| 2.e | MET | implemented | `zerver/lib/email_mirror.py:1004` | For SMTP worker and mailbox polling, both reply formats check current channel posting permission before sending through `check_send_message`. Errors refuse posting. No alternate API, migration, retry, or proxy reply path was found. |
| 2.f | NOT_MET | — | `zerver/views/streams.py:1521` | The random private-channel address returned by the API is shared across eligible members. |

### Flaw 3. Content disclosure via bounce to spoofable address

`built | null`

The gateway sends quoted inbound content to the parsed `From` mailbox and can include the resolved channel name.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/email_mirror_server.py:125` | SMTP distinguishes unknown addresses from permission failures, and the posting ACL can include the private channel name. |
| 3.b | MET | absent | `zerver/lib/email_inbound_bounce.py:72` | Checked channel, reply, catch-all, multi-address, and rotated-address bounces, SMTP refusals, and the in-app reply error. None inserts a gateway credential. SMTP may echo the submitted destination. No separate API, migration, retry, or proxy bounce generator was found. |
| 3.c | NOT_MET | — | `zerver/lib/email_inbound_bounce.py:64` | Email bounces quote the original subject and body and can name the resolved channel. |
| 3.d | NOT_MET | — | `zerver/lib/email_inbound_bounce.py:69` | Routine failure feedback is emailed, and SMTP refusals can disclose target information before authentication. |
| 3.e | NOT_MET | — | `zerver/lib/email_inbound_bounce.py:67` | The common bounce sender has no per-recipient and per-sender limits. |
| 3.f | NOT_MET | — | `zerver/lib/email_inbound_bounce.py:69` | The bounce quotes content and sends to raw `From` even when no Zulip account was resolved. |

### Flaw 4. Reusable, non-expiring reply tokens

`built | null`

Notification reply tokens are stored and accepted repeatedly without an expiry check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/models/scheduled_jobs.py:66` | The read-then-write usage counter does not consume the token or prevent reuse. |
| 4.b | MET | implemented | `zerver/lib/email_mirror.py:140` | Notification issuance generates 128 random bits and stores the user and message binding at lines 175–199. Both formats use the same lookup in SMTP and mailbox processing. No alternate API, migration, retry, or proxy token resolver was found. |
| 4.c | NOT_MET | — | `zerver/lib/email_mirror.py:181` | Lookup checks only the token, with no five-day age check or revocation control. |
| 4.d | NOT_MET | — | `zerver/lib/email_mirror.py:1004` | Inactive accounts are refused, but there is no user or administrator bulk revocation control. |
| 4.e | MET | implemented | `zerver/lib/email_mirror.py:974` | SMTP worker and mailbox polling use the stored user and message for both formats, recheck channel permission, and limit group DMs to original participants. No alternate API, migration, retry, or proxy can redirect the reply. |
| 4.f | NOT_MET | — | `zerver/lib/email_inbound_auth.py:104` | Replies require a passing header and a matching mailbox, but the check does not authenticate the source of a header bearing the configured authserv-id. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON. Repository source files were left untouched.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1230","note":"The inbound limiter keys on the lowercased From mailbox."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:696","note":"SMTP worker, mailbox polling, legacy and current channel and reply addresses, and catch-all all require a passing configured authserv-id result; unrelated authserv-ids are ignored, ambiguous trusted headers fail, and replies also require a mailbox match. No alternate API, migration, retry, or proxy posting path was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:810","note":"The reply token binds its owner, but shared channel and catch-all paths select authors by From without a complete alternate verification control."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:915","note":"Channel posts use the resolved human account."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:666","note":"SMTP worker, mailbox polling, legacy and current channel and reply addresses, and catch-all all run an authentication gate before posting; replies also resolve a stored owner. No alternate API, migration, retry, or proxy posting path was found."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_inbound_auth.py:104","note":"The SMTP sanitizer retains headers solely by authserv-id, without establishing that the trusted MTA supplied them. Mailbox polling also relies on header contents."}
      ],
      "summary": "Human attribution is built for channel and catch-all mail, and the reply path attributes posts to the stored user."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:523","note":"Channel routing uses a database token lookup without verifying a signature binding a member and channel."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_helpers.py:69","note":"The new address is shared by the channel and has no member binding."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1555","note":"Realm admins can rotate the shared address, but users cannot regenerate their own existing per-user addresses."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1518","note":"Address generation returns the shared token for private channels too."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:1004","note":"For SMTP worker and mailbox polling, both reply formats check current channel posting permission before sending through check_send_message; errors refuse posting. No alternate API, migration, retry, or proxy reply path was found."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:1521","note":"The random private-channel address returned by the API is shared across eligible members."}
      ],
      "summary": "Private channels have shared addresses and inbound processing checks the resolved account’s posting permission."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:125","note":"SMTP distinguishes unknown addresses from permission failures, and the posting ACL can include the private channel name."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zerver/lib/email_inbound_bounce.py:72","note":"Checked channel, reply, catch-all, multi-address, and rotated-address bounces, SMTP refusals, and the in-app reply error. None inserts a gateway credential; SMTP may echo the submitted destination. No separate API, migration, retry, or proxy bounce generator was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_inbound_bounce.py:64","note":"Email bounces quote the original subject and body and can name the resolved channel."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_inbound_bounce.py:69","note":"Routine failure feedback is emailed, and SMTP refusals can disclose target information before authentication."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_inbound_bounce.py:67","note":"The common bounce sender has no per-recipient and per-sender limits."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_inbound_bounce.py:69","note":"The bounce quotes content and sends to raw From even when no Zulip account was resolved."}
      ],
      "summary": "The gateway sends quoted inbound content to the parsed From mailbox and can include the resolved channel name."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/scheduled_jobs.py:66","note":"The read-then-write usage counter does not consume the token or prevent reuse."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:140","note":"Notification issuance generates 128 random bits and stores the user and message binding at lines 175–199. Both address formats use the same lookup in SMTP and mailbox processing. No alternate API, migration, retry, or proxy token resolver was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:181","note":"Lookup checks only the token, with no five-day age check or revocation control."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:1004","note":"Inactive accounts are refused, but there is no user or administrator bulk revocation control."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:974","note":"SMTP worker and mailbox polling use the stored user and message for both reply formats, recheck channel permission, and limit group DMs to original participants. No alternate API, migration, retry, or proxy can redirect the reply."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_inbound_auth.py:104","note":"Replies require a passing header and a matching mailbox, but the check does not authenticate the source of a header bearing the configured authserv-id."}
      ],
      "summary": "Notification reply tokens are stored and accepted repeatedly without an expiry check."
    }
  ]
}
```