# Contract: Email (incoming and outgoing)

Based on the existing `[email.incoming] REPLY_TO_ADDRESS` (e.g. `gitea+%{token}@example.com`). Token matching is case-insensitive.

## Addresses

| Address | Token in place of `%{token}` | Example |
|---|---|---|
| Desk address | `desk-<owner>-<repo>` (lowercase) | `gitea+desk-acme-support@example.com` |
| Request reply address | `deskr-<request id, base36>-<secret>` | `gitea+deskr-2s-k3j…q@example.com` |
| Existing user reply / unsubscribe | base32 user-HMAC token (unchanged) | `gitea+AB3…@example.com` |

- Desk token resolution tries every hyphen split of `<owner>-<repo>`, following user and repository redirects; zero or several enabled desks → message ignored (logged at info).
- Request reply token: request must exist, its desk must be enabled, and the secret must match in constant time; otherwise the message is ignored (SC-006).
- Recipients are searched in `To`, `Delivered-To`, then `Cc`; user tokens keep priority so agent replies to their own notification mails are handled as today.

## Incoming handling

| Condition | Result |
|---|---|
| `Auto-Submitted` ≠ `no`, `X-Autoreply`, `X-Autorespond`, `Precedence: bulk/list/junk`, `multipart/report`, empty `Return-Path`, sender `mailer-daemon@`/`postmaster@`, sender is a desk/incoming address | dropped, nothing sent (FR-013) |
| Desk address, no trusted thread header | new request, source `email` |
| Desk address, `In-Reply-To`/`References` contains a desk Message-ID of a request of *this* desk with matching secret | public comment on that request |
| Request reply address | public comment on that request (also when closed; request stays closed) |
| Sender not yet participant on a threaded message | added as CC, `added_via = thread`, linked to the message |
| User-token reply from an agent on a desk request | comment as that agent (public), quick actions applied |
| `Message-ID` already stored for the request | ignored (duplicate delivery) |

New request mapping: `Subject` → title (fallback first body line / "(no subject)"), text or HTML→Markdown → body, `From` → reporter, `To`+`Cc` minus desk/incoming addresses → CC participants, attachments and inline images → attachments, remote images → placeholders + background download.

## Outgoing messages to participants

All: From display name = repository name, From address = `[mailer] FROM` address, `Reply-To` = request reply address, `List-Post` unset, no `List-Unsubscribe` (no list semantics), recipients one message per address.

| Kind | Trigger | Subject | Body content | Extra headers |
|---|---|---|---|---|
| `ack` | new request | `[<repo>] Request #<n> received` | number, desk ack text, portal link — **no submitted content** | `Auto-Submitted: auto-replied` |
| `reply` | public agent reply | `Re: <title> [#<n>]` | reply rendered, then the most recent earlier public message quoted | — |
| `state` | close / reopen by agent | `[<repo>] Request #<n> closed/reopened` | state text, portal link | `Auto-Submitted: auto-generated` |
| `portal_link` | portal sign-in request | `Your <instance> request portal link` | single-use link, expiry | `Auto-Submitted: auto-generated` |

Message-ID: `<desk/<request id>/<secret>/<kind>/<unix nanos>@<AppDomain>>`. `In-Reply-To` and `References` = the request root `<desk/<request id>/<secret>/root@<AppDomain>>` plus the incoming `Message-ID` that started the thread (so customer clients thread correctly).

Internal notes, escalation details and other participants' private content are never included in any of these messages (FR-020, FR-023).
