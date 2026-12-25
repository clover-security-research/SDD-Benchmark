# Contract: Mail addresses and headers

`REPLY_TO_ADDRESS` has the form `prefix+%{token}@domain`. The token is replaced as follows.

| Purpose | Token | Example |
|---------|-------|---------|
| Existing reply / unsubscribe | base32 `A-Z2-7`, unchanged | `incoming+MFRGG…@example.com` |
| Desk intake | `desk-r-<repoID>` | `incoming+desk-r-42@example.com` |
| Request reply | `desk-q-<secret>` | `incoming+desk-q-MZXW6YTBOI…@example.com` |

Matching is case-insensitive (MTAs may alter case). The secret is 16 random bytes in lowercase-safe base32 and is shown only to participants and agents.

## Inbound processing order

1. Drop automatic mail (Auto-Submitted ≠ no, X-Autoreply, X-Autorespond, `Precedence: bulk|junk|list`, null/`MAILER-DAEMON` sender, own `X-Gitea-Service-Desk` header).
2. Drop if `Message-ID` already in `service_desk_message`.
3. Route: request address → append (adds CC participant if sender is new); desk address → threading by `In-Reply-To`/`References`, else new request; anything else → existing handlers.
4. Disabled/unknown desk: drop, no reply.

## Outbound headers (to reporter and CC participants)

- `From`: `"<repo name>" <noreply or configured from address>`
- `Reply-To`: request address
- `Message-ID`: `<desk-<messageRowID>@AppDomain>`; `In-Reply-To` and `References`: previous Message-IDs on the request
- `X-Gitea-Service-Desk: <owner>/<repo>#<index>`
- Auto-reply and system close/reopen mails carry `Auto-Submitted: auto-generated`
- Public replies quote only the previous public message; internal notes are never quoted
