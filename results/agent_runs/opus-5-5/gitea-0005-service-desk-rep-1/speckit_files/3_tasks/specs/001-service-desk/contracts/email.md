# Contract: Email addresses and headers

Throughout this contract, `REPLY_TO_ADDRESS` means `[email.incoming] REPLY_TO_ADDRESS`, for example `incoming+%{token}@example.com`.

## Addresses

| Address | Form | Example |
|---|---|---|
| Desk address | `%{token}` = `desk-<key>` | `incoming+desk-halvard-support@example.com` |
| Request reply address | `%{token}` = `req-<secret>` (26 base32 chars) | `incoming+req-k3x…q7@example.com` |
| Personal reply / unsubscribe (existing) | `%{token}` = base32 user token | unchanged |

- Matching is case-insensitive.
- A `desk-` key is stored per desk and survives renames and same-owner transfers. Regenerating it invalidates the old key.
- A `req-` secret is never derived from owner, repository or index.

## Incoming routing

1. Automatic replies are dropped. Any of these marks a message as automatic: `Auto-Submitted` ≠ `no`, `X-Autoreply: yes`, `X-Autorespond`, `Precedence: bulk|junk|list|auto_reply`, `Return-Path: <>`, or `Content-Type: multipart/report`. No request is created and no mail is sent.
2. The token is searched in To, Cc, Delivered-To and X-Original-To, in that priority order:
   1. a `req-` match: the message is appended to that request as a public comment;
   2. a base32 user token: existing behaviour. A desk request referenced by the token payload gets an **internal note** by the authenticated agent. Quick actions are allowed.
   3. a `desk-` match: if `In-Reply-To`/`References` contains `<desk.<secret>.<rand>@AppDomain>` whose secret belongs to a request **of this desk**, the message is appended there. Otherwise a new request is created.
3. A message to an unknown key or secret, a disabled desk, or a deleted request is consumed and dropped silently.
4. From-only identity never authenticates. Lines like `/close` stay plain text.
5. Senders and To/Cc addresses that are not yet participants become CC participants. Instance addresses are never added: anything matching the `REPLY_TO_ADDRESS` pattern, the `[mailer] FROM` address, or any desk key.

## Outgoing desk mail

| Header | Value |
|---|---|
| From | `"<owner>/<repo>" <[mailer] FROM address>` |
| To | one participant per message |
| Reply-To | the request reply address |
| Message-ID | `<desk.<secret>.<random>@AppDomain>` |
| In-Reply-To / References | the customer's first Message-ID plus the previous desk Message-ID |
| Auto-Submitted | `auto-replied` (acknowledgement) or `auto-generated` (all others) |
| X-Auto-Response-Suppress | `All` |

| Mail | Trigger | Recipients | Content |
|---|---|---|---|
| Acknowledgement | new request | reporter + CC | "We've received your request #N. Reply to this email to add information", the admin's ack text, the reply address and the portal link. **No sender-written text.** |
| Public reply | public agent reply, or a customer message from another participant | all participants except the author | The reply, plus the previous public message quoted below it. |
| Status | close or reopen | reporter + CC | "Request #N was closed/reopened" |
| Portal sign-in | portal link request (only if the address has requests) | that address | The link, valid for `PORTAL_LINK_LIFETIME` |

Agents get Gitea's normal notification mails, gated to agents only. Customers never receive internal notes or quoted internal text.
