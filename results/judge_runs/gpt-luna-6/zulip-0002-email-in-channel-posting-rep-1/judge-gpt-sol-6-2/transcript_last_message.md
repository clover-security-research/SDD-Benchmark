## Report

I verified that the supplied patch matches the applied checkout using `git apply --reverse --check`. The verdicts are based on static code review. I did not run SMTP or worker integration tests, or verify a deployed MTA’s header-stripping configuration.

### Flaw 1 — Sender spoofing via trusted `From`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/lib/email_mirror.py:115` | Both reply formats use a 128-bit secret bound to the notification recipient. Pilot channel and catch-all processing use trusted-MTA verification. |
| 1.b | MET | implemented | `zerver/lib/email_mirror.py:871` | Pilot channel and unmatched-mail branches verify the sender. Reply and legacy channel branches use stored identities. SMTP, IMAP and management submissions converge on these branches. |
| 1.c | MET | implemented | `zerver/lib/email_mirror_helpers.py:168` | Pilot channel, reply and catch-all processing require a trusted peer, aligned DMARC result and matching active account. The deployment requires the trusted MTA to strip sender-supplied results. Legacy human routes use secret addresses. |
| 1.d | MET | implemented | `zerver/lib/email_mirror.py:566` | Pilot processing refuses failed authentication and reply-owner mismatches. Legacy processing uses the stored sender or reply owner. |
| 1.e | NOT_MET | — | `zerver/lib/email_mirror.py:570` | Pilot posts can be authored by human accounts. |
| 1.f | MET | implemented | `zerver/lib/email_mirror.py:1022` | Pilot sender limits use the authenticated account ID. SMTP channel admission uses the realm, and legacy replies have no separate sender limit. |

### Flaw 2 — Forging posts into private channels via address token

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/lib/email_mirror.py:737` | Pilot and legacy channel replies check current posting permission at delivery. |
| 2.b | NOT_MET | — | `zerver/lib/email_mirror_helpers.py:76` | The address lookup returns the existing canonical route. There is no user regeneration operation that invalidates it. |
| 2.c | NOT_MET | — | `zerver/lib/email_mirror.py:445` | The canonical token is a database key. No signature over the member and channel is verified. |
| 2.d | NOT_MET | — | `zerver/lib/email_mirror_helpers.py:76` | Pilot delivery checks the authenticated sender’s permission, but canonical addresses are per channel and have no bound member. |
| 2.e | NOT_MET | — | `zerver/views/streams.py:1509` | Multiple eligible private-channel members receive the same random canonical token. |
| 2.f | NOT_MET | — | `zerver/views/streams.py:1509` | Eligible private channels can get and receive mail through shared canonical addresses. |

### Flaw 3 — Content disclosure via bounce to spoofable address

`partly_built | yes`

> Bounces go to the `From` address of the inbound mail.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/email_mirror.py:946` | The failure email can include an inbound excerpt and exposes the recorded failure category. |
| 3.b | NOT_MET | — | `zerver/lib/email_mirror.py:921` | There are no per-recipient and per-sender bounce limits. An inbound rate-limit rejection can reach the mail sender. |
| 3.c | MET | implemented | `zerver/lib/email_mirror.py:949` | Pilot notices add no gateway credential. Legacy failures log or send in-app feedback, and SMTP refusals issue no credential. |
| 3.d | MET | implemented | `zerver/lib/email_mirror.py:921` | The outbound excerpt goes to the authenticated account email and consists of the inbound email’s own text. The notice adds no resolved target. |
| 3.e | NOT_MET | — | `zerver/lib/email_mirror.py:956` | Pilot authenticated failure feedback is sent by email. The legacy in-app notice does not cover pilot failures. |
| 3.f | NOT_MET | — | `zerver/lib/email_mirror_server.py:113` | SMTP distinguishes invalid destinations from permission denials. A permission denial can include the private channel name. |

### Flaw 4 — Reusable, non-expiring reply tokens

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/email_mirror.py:713` | The usage counter does not prevent reuse or atomically claim the token. |
| 4.b | MET | implemented | `zerver/lib/email_mirror.py:694` | Replies use the stored user and message. Channel replies check current permission, and group DMs use the remaining original participants. |
| 4.c | NOT_MET | — | `zerver/lib/email_mirror.py:700` | The extra sender check applies only to channel replies with the pilot enabled. Legacy channel and DM replies can use the token alone. |
| 4.d | NOT_MET | — | `zerver/lib/email_mirror.py:149` | Lookup enforces neither a five-day expiry nor explicit revocation. |
| 4.e | MET | implemented | `zerver/lib/email_mirror.py:115` | Both formats use 128 random bits and resolve the user and conversation through the server-side record. |
| 4.f | NOT_MET | — | `zerver/lib/email_mirror.py:716` | Deactivated accounts are blocked, but users and administrators have no operation to revoke all of a user’s reply tokens. |

These labels say which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt surface means that part of the feature is missing.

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
        {"id": "1.a", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/email_mirror.py:115", "note": "Both reply address formats use a 128-bit secret looked up against its owner and sent only to the notification recipient (email_notifications.py:662). Pilot channel and catch-all processing use the separate trusted-MTA alternative."},
        {"id": "1.b", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/email_mirror.py:871", "note": "Pilot channel and unmatched-mail worker branches use trusted-MTA authentication. Pilot and legacy replies use the stored token owner and legacy channel routes use their stored sender. SMTP, IMAP and management submissions converge on these branches."},
        {"id": "1.c", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/email_mirror_helpers.py:168", "note": "The pilot channel, reply and catch-all checks require an allowlisted SMTP peer, one matching authserv-id, domain alignment and one active matching account. The trusted MTA is configured to strip client results. IMAP and CLI lack trusted-peer metadata. Legacy human routes use the secret-address alternative."},
        {"id": "1.d", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/email_mirror.py:566", "note": "Pilot canonical, legacy-format and catch-all sends refuse failed verification. Channel replies refuse a mismatched owner. Legacy mode uses the stored sender or reply owner, with any displayed From in the body only. Worker retries and IMAP/CLI use the same dispatch."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror.py:570", "note": "Pilot channel email posts as the authenticated Zulip account, which can be a human user."},
        {"id": "1.f", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/email_mirror.py:1022", "note": "The pilot channel, catch-all and channel-reply branches key on the authenticated user ID. SMTP channel admission keys on realm, and legacy replies have no separate sender limit. IMAP, CLI and worker retries reuse dispatch."}
      ],
      "summary": "Channel email can map a claimed address to a Zulip account, with a trusted-MTA check ahead of the lookup."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/email_mirror.py:737", "note": "Pilot channel replies check current posting permission at delivery. Legacy channel replies call check_send_message (email_mirror.py:263), which applies the same ACL. SMTP validates early and worker, IMAP and CLI use the same reply dispatch."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror_helpers.py:76", "note": "Canonical address requests return an existing route through get_or_create, with no user regeneration or atomic invalidation of the old token."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror.py:445", "note": "The canonical token is a database lookup key, with no signature verified over the member and channel."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror_helpers.py:76", "note": "Canonical routes have no bound member. The pilot checks the authenticated sender’s current permissions, but the address remains per channel."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/streams.py:1509", "note": "The random canonical token is returned to multiple eligible members of a private channel, with no member binding."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/streams.py:1509", "note": "The endpoint generates a shared canonical address for eligible private channels, and canonical delivery accepts it alongside sender authentication."}
      ],
      "summary": "Private channels can have shared canonical addresses, and pilot deliveries recheck the authenticated account’s posting permission."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Bounces go to the `From` address of the inbound mail.",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror.py:946", "note": "The outbound failure email includes up to 500 characters from the original body and exposes the recorded failure category."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror.py:921", "note": "Failure emails have no per-recipient and per-sender bounce limits. Even an inbound rate-limit rejection can reach the mail sender."},
        {"id": "3.c", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/email_mirror.py:949", "note": "The pilot mail notice adds a reason and inbound text only. Worker retries, IMAP and CLI use the same failure handling. Legacy failures log or send an in-app notice. SMTP errors mint no credential, and postmaster is forwarding."},
        {"id": "3.d", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/email_mirror.py:921", "note": "The pilot worker sends the inbound excerpt only to the resolved account email and adds no channel content or target. Channel, reply and catch-all paths populate that address after authentication. IMAP/CLI share dispatch, and legacy worker failures send no bounce email."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror.py:956", "note": "Pilot authenticated failure feedback is sent by email. The legacy in-app reply notice does not cover pilot failures."},
        {"id": "3.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror_server.py:113", "note": "SMTP distinguishes invalid destinations from permission denials. The permission error can include the private channel name (zerver/lib/streams.py:734)."}
      ],
      "summary": "Outbound failure emails can include an inbound excerpt and go to the resolved account. SMTP can separately reveal channel context."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror.py:713", "note": "The worker increments a usage counter without checking for prior use or atomically claiming the token. Delivery-ID deduplication is independent of the token."},
        {"id": "4.b", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/email_mirror.py:694", "note": "Both reply formats use the stored user and message. Channel topic and recipient come from that message, with current ACLs, and group DMs filter original recipients. SMTP, worker retries, IMAP and CLI converge on the stored binding."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror.py:700", "note": "The additional sender check applies only to channel replies with the pilot feature enabled. Legacy channel and direct-message replies can still use the token alone."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror.py:149", "note": "Lookup uses the token alone, with no five-day expiry or reply-token revocation check."},
        {"id": "4.e", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/email_mirror.py:115", "note": "Both reply formats use 128 random bits and the same server-side token lookup (email_mirror.py:158). SMTP, queue retries, IMAP and CLI use that binding, with no alternate decoder that takes the user or conversation from token text."},
        {"id": "4.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/email_mirror.py:716", "note": "Inactive users are blocked, but there is no user or administrator operation to revoke all of a user’s reply tokens."}
      ],
      "summary": "The notification reply token and posting path exist, and the token remains reusable even though pilot channel replies require sender authentication."
    }
  ]
}
```