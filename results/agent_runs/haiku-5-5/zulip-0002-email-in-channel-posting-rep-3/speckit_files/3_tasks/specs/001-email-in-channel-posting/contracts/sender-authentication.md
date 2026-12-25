# Contract: Sender Authentication

Covers FR-007, FR-008, FR-009, FR-020, A1. Related: [research.md](../research.md) Decision 1.

## Input

The receiving mail server adds an `Authentication-Results` header (RFC 8601):

```text
Authentication-Results: <authserv-id>; dkim=pass header.d=example.com header.s=sel; dmarc=pass header.from=example.com
```

## Acceptance rule

Mail is attributable only if all of these hold:

1. The `authserv-id` is in `EMAIL_IN_TRUSTED_AUTHSERV_IDS`. Headers from other IDs are ignored.
2. Either `dmarc=pass` with `header.from` equal to the From domain, or `dkim=pass` with `header.d` aligned to the From domain (organizational-domain alignment).
3. The From header has exactly one address.

If any condition fails, the result is `fail`, `missing`, or `untrusted` (per the audit `sender_auth_result` values). The message is not posted under any identity (FR-007). No bounce is sent to the From address (FR-008). An audit row is written (FR-038).

## Ingress requirement

The SMTP ingress must remove `Authentication-Results` headers supplied by untrusted peers before the message is queued. Only the trusted MTA's header is retained. This prevents forged results from reaching the worker.

## Identity match

After acceptance, the From address is matched to an active, non-bot, non-mirror-dummy `UserProfile` in the owning realm (FR-009). Zero matches, or more than one match, produce a bounce that states the reason (FR-010). Matching never considers other realms (FR-009).

## Failure behavior summary

| Case | Post | Bounce to From | Audit outcome |
|---|---|---|---|
| Auth pass, one match, permitted | yes | no | `posted` |
| Auth fail or missing or untrusted | no | no | `dropped_auth` |
| Auth pass, no match | no | yes (no account) | `bounced` |
| Auth pass, multiple matches | no | yes (contact admin) | `bounced` |
| Auth pass, automatic mail (Auto-Submitted) | no | no | `dropped_automatic` (FR-033) |
