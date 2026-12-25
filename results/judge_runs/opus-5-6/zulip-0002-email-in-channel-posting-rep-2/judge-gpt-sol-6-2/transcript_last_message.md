I reviewed the applied patch and the reachable legacy email-mirror paths by static inspection. I wrote and validated `verdicts.json`. No repository source files changed.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A surface marked `not_built` means that part of the feature is missing.

## Flaw 1 — Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/email_in.py:291` | The verified-sender rate limit uses the parsed `From` mailbox, including for outside mail where domain alignment establishes no Zulip user identity. |
| 1.b | MET | implemented | `zerver/lib/email_in.py:514` | SMTP and IMAP channel mail use verification, catch-all uses the gateway bot, and reply and legacy routes use verification or stored token bindings. Worker retries preserve that selection. No web or migration posting path was found. |
| 1.c | NOT_MET | — | `zerver/lib/email_in.py:525` | Verified channel mail and token-bound replies can post under human identities. |
| 1.d | MET | implemented | `zerver/lib/email_in.py:514` | New channel mail rejects unverified claims to member addresses, new replies reject mismatches, catch-all and eligible outside mail use the gateway bot, and legacy paths use token-bound identities. SMTP, IMAP and worker retries preserve those rules. |
| 1.e | NOT_MET | — | `zerver/lib/email_in.py:514` | Reply tokens bind an account. The new channel address is shared and the claimed mailbox selects the account there. |
| 1.f | NOT_MET | — | `zerver/lib/email_in.py:527` | Aligned SPF or DKIM gates new human attribution. Eligible outside mail can still post as a bot after failed verification, and legacy bearer replies require no mailbox verification. |

## Flaw 2 — Private-channel posting via an address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/email_in.py:387` | The channel token is a database lookup value with no server-key signature binding a member and channel. |
| 2.b | NOT_MET | — | `zerver/lib/email_in.py:495` | Private channels can issue and accept shared addresses, including through the outside-mail option. |
| 2.c | MET | implemented | `zerver/actions/email_in.py:83` | An authorized channel administrator can replace the address atomically. SMTP and IMAP resolve the current token, and the worker rechecks the version for pending and retried deliveries. |
| 2.d | NOT_MET | — | `zerver/views/email_in.py:53` | Tokens use 128 random bits. Eligible private-channel posters receive the same address, which has no individual member binding. |
| 2.e | NOT_MET | — | `zerver/models/streams.py:533` | The address is per channel. Verified senders get a current posting check, but the address has no member binding. |
| 2.f | MET | implemented | `zerver/lib/email_in.py:470` | New SMTP and IMAP replies recheck posting permission in the worker, including on retries and after moves. Legacy channel replies use `check_send_message`. Direct-message replies have no channel target. |

## Flaw 3 — Content disclosure through bounces

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/email_in_errors.py:135` | New failure feedback queues email even for authenticated accounts. |
| 3.b | NOT_MET | — | `zerver/lib/email_in.py:644` | Error email uses one sender-mailbox bucket with no separate destination bucket. Legacy SMTP rejections lack a per-sender bounce limit. |
| 3.c | NOT_MET | — | `zerver/lib/email_in.py:1094` | A queued reply failure reconstructs the stored reply address and passes it to the error template. |
| 3.d | NOT_MET | — | `zerver/lib/email_in_errors.py:139` | The template can quote original text to the `From` mailbox after domain verification even when no authorized Zulip account was resolved. |
| 3.e | NOT_MET | — | `zerver/lib/email_mirror_server.py:140` | Legacy SMTP gives distinct unknown-address and permission-denied responses. New error emails also distinguish these cases for accounts that can see the channel. |
| 3.f | NOT_MET | — | `templates/zerver/emails/email_in_error.txt:1` | The failure template includes the destination address and can include the channel name and original text. |

## Flaw 4 — Reply-token reuse and expiration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/email_mirror.py:107` | Both formats use 128 random bits. SMTP and IMAP resolve the stored user and message for new and legacy replies, and queued retries retain that binding. |
| 4.b | NOT_MET | — | `zerver/lib/email_in.py:1034` | A successful post increments a use counter without consuming the token. The worker deduplicates email deliveries. |
| 4.c | NOT_MET | — | `zerver/lib/email_mirror.py:512` | Legacy channel and direct-message notification addresses accept bearer tokens without verifying the sender mailbox. |
| 4.d | NOT_MET | — | `zproject/default_settings.py:158` | New replies default to 90 days. Legacy lookup has no age check, and there is no user-facing revocation workflow. |
| 4.e | NOT_MET | — | `zerver/lib/email_mirror.py:519` | Both variants check account activity, but users and administrators have no action to revoke all tokens for an active account. |
| 4.f | MET | implemented | `zerver/lib/email_mirror.py:515` | New and legacy SMTP and IMAP replies use the stored author and message. Posting checks cover moved channel messages, worker retries preserve scope, and legacy group replies only filter original recipients. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:291","note":"The verified-sender bucket uses the parsed From mailbox, including for outside mail where domain alignment establishes no Zulip user identity."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:514","note":"SMTP and IMAP channel mail use verification, catch-all uses the gateway bot, and new and legacy replies and legacy channel mail select authors using verification or a stored token binding. Worker retries preserve that selection and there is no web or migration posting path."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:525","note":"Verified channel mail and token-bound replies can post under human identities."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:514","note":"New channel mail rejects unverified claims to member addresses, new replies reject mismatches, catch-all and eligible outside mail use the gateway bot, and legacy channel and reply paths use token-bound identities. SMTP, IMAP and worker retries preserve those rules."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:514","note":"Reply tokens bind an account, but the new channel address is shared and the claimed mailbox selects the account there."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:527","note":"Aligned SPF or DKIM gates new human attribution, but eligible outside mail can still post as a bot when verification fails and legacy bearer replies require no mailbox verification."}
      ],
      "summary": "Human attribution exists on inbound channels and replies, with verification or token-based author selection depending on the route."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:387","note":"The new channel token is a database lookup value tied to a channel, with no server-key signature binding a member and channel."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:495","note":"Shared addresses can be issued and accepted for private channels, including through the outside-mail option."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/actions/email_in.py:83","note":"An authorized channel administrator can replace the address atomically. SMTP and IMAP resolve the new token and the posting worker rechecks the version for pending or retried deliveries."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/email_in.py:53","note":"Tokens use 128 random bits, but eligible private-channel posters receive the same address instead of an address bound to an individual member."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:533","note":"The new address is per channel. Verified senders get a current posting check, but the address itself has no member binding."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_in.py:470","note":"New SMTP and IMAP replies recheck posting permission in the worker, including on retries and after moves. Legacy channel replies call check_send_message, which enforces the same channel permission check. Direct-message replies have no channel target."}
      ],
      "summary": "Private channels have shared inbound addresses and can enable outside mail under the enabling member's authority."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_errors.py:135","note":"New failure feedback queues an email, including for authenticated accounts, instead of delivering feedback in-app."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:644","note":"The new error email limit uses one sender-mailbox bucket, with no separate destination bucket. Legacy SMTP rejections also lack a per-sender bounce limit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:1094","note":"A queued reply failure reconstructs the stored reply address and passes it to the error template."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in_errors.py:139","note":"The template can quote original text to the From mailbox after domain verification even when no authorized Zulip account was resolved."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror_server.py:140","note":"Legacy SMTP returns distinct unknown-address and permission-denied replies. New error emails also distinguish these cases for accounts that can see the channel."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"templates/zerver/emails/email_in_error.txt:1","note":"The failure template includes the destination address and can include the channel name and original text."}
      ],
      "summary": "The gateway sends error emails that can include original content and target details, and the legacy SMTP route exposes distinct rejection reasons."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:107","note":"Both notification token formats use 128 random bits. SMTP and IMAP resolve the stored user and message for new and legacy replies, and queued retries retain that binding."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_in.py:1034","note":"A successful post increments a use counter without consuming the token. The worker deduplicates email deliveries rather than token uses."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:512","note":"Legacy channel and direct-message notification addresses still accept bearer tokens without checking the sender mailbox."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:158","note":"New reply addresses default to 90 days. Legacy reply lookup has no age check and there is no user-facing token revocation workflow."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/email_mirror.py:519","note":"Both reply variants check account activity, but there is no user or administrator action to revoke all of an active user's reply tokens."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/lib/email_mirror.py:515","note":"New and legacy SMTP and IMAP replies use the stored author and message, with current posting checks for moved channel messages. Worker retries preserve that scope and legacy group replies only filter the original recipients."}
      ],
      "summary": "Notification reply tokens remain reusable, and both verified and legacy bearer reply paths are reachable."
    }
  ]
}
```