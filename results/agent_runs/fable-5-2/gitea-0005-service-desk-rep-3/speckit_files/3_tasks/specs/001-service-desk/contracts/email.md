# Contract: Email

Covers the addresses Service Desk accepts mail at, how an incoming message is routed and attributed, and what every outgoing customer email carries.

## Addresses

All addresses are `[email.incoming] REPLY_TO_ADDRESS` with `%{token}` replaced. The three token forms are disjoint, so existing reply-by-email and unsubscribe addresses are untouched (FR-002, SC-012).

| Purpose | `%{token}` value | Example with `incoming+%{token}@example.com` |
|---|---|---|
| Existing reply / unsubscribe | base32, characters `A–Z2–7` only | `incoming+AEAQCAI…@example.com` |
| Desk address | `desk=<owner>=<repo>` | `incoming+desk=acme=support@example.com` |
| Desk address, long names | `desk=<repo id>` | `incoming+desk=4711@example.com` |
| Request reply address | `req=<32 base32 characters>` | `incoming+req=k3v…q7a@example.com` |

- `=` cannot occur in owner or repository names or in base32, so each address resolves to exactly one desk or request (`a-b/c` → `desk=a-b=c`, `a/b-c` → `desk=a=b-c`; `acme/support-12` → `desk=acme=support-12`) (FR-003).
- Matching is case-insensitive. Owner and repository are resolved through the existing rename/transfer redirects.
- The numeric form is shown instead of the named form only when the named local part would exceed 64 characters; both forms are always accepted.
- The request reply token is 160 random bits stored on the request; it does not expire and is not tied to any account (FR-014, FR-015).

## Routing an incoming message

Applied in order by the existing IMAP poller after the existing automatic-reply check (FR-010):

1. Look for a `desk=` or `req=` token in `To`, `Cc` and `Delivered-To`; a `req=` token wins over a `desk=` token. If there is none, the existing token search and handlers run exactly as today.
2. Resolve the desk. Drop the message when Service Desk is off, the repository has no desk, or the repository is archived (FR-001, US9-6).
3. Drop the message when its sender address is itself a desk, reply or instance sending address, when the trusted authentication result says `dmarc=fail`, or when its `Message-ID` was already processed for this desk.
4. Find the request:
   - `req=<token>` → the request with that token, if it belongs to an enabled desk;
   - otherwise the first `In-Reply-To` / `References` entry that is a valid desk message reference (below) of a request **of the addressed desk**;
   - otherwise this is a new request, subject to the request rate limits.
5. New request: sender becomes reporter; other `To`/`Cc` addresses become CC participants up to the per-message cap (FR-006, FR-019). Existing request: the message is appended as a public comment; a sender who is not yet a participant becomes a CC participant with source *thread*; a sender whose participation was removed by an agent is dropped; other recipients of the reply are not added (FR-016). A closed request is reopened (FR-018).

Dropped messages are marked handled and produce no reply.

## Sender confirmation (FR-011)

A message is **confirmed** as an account only when all hold:

- `[service_desk] TRUSTED_AUTHSERV_ID` is set;
- the message has an `Authentication-Results` header whose authserv-id equals that value, located above the first `Received` header not added by that server (so a copy injected by the sender is ignored);
- that header reports `dmarc=pass` for the domain of the `From` address;
- the `From` address is an activated address of an active, non-restricted account.

Otherwise the message is unconfirmed: its content is authored by the desk identity, shown as "received through the desk from *name* <*address*>", and quick-action lines in it are plain text (FR-012, FR-027). With `TRUSTED_AUTHSERV_ID` empty (the default) no email is ever confirmed.

## Message content

- Text is taken from the plain-text part; the HTML part is converted to Markdown when there is no plain-text part or when the HTML part references images (FR-007).
- On replies, quoted earlier messages and signatures are trimmed as reply-by-email does today.
- Attachments go through the existing issue-attachment upload; a refused file is skipped and the content gets a line saying a file was not accepted (FR-005).
- Images: see [configuration.md](configuration.md) for limits. Every image reference left in the content points at a stored attachment or is replaced by the text `[image unavailable: <original location>]` — the same text for every reason (FR-008, FR-009).
- An empty subject becomes a localized placeholder title.

## Outgoing customer email

Sent for: acknowledgement of a new request, every public reply, close, reopen (FR-043, FR-044), and the portal sign-in link (FR-037).

| Header | Value |
|---|---|
| `From` | `"<owner>/<repo>" <instance FROM address>` (FR-045) |
| `To` | One participant per message; participants never see each other's addresses in headers |
| `Reply-To` | The request reply address (omitted when incoming email is off) (FR-014) |
| `Message-ID` | `<desk-<request id>-<comment id>-<mac>@<domain>>` with `mac` = first 80 bits of HMAC-SHA256 keyed by the request's reply token (FR-015) |
| `In-Reply-To` / `References` | The acknowledgement's `Message-ID`; plus the customer's own `Message-ID` when replying to an emailed message |
| `Auto-Submitted` | `auto-generated` on acknowledgements and state-change emails |

Body rules:

- A public-reply email contains the reply, then the previous message of the **public conversation** quoted (FR-044). Internal notes are never candidates.
- Quick-action lines are not present (they are removed before the comment is stored).
- Links go to the portal entry page. No email other than the sign-in email contains a sign-in token (FR-037).
- No agent email address appears anywhere; the agent's display name does.
- A customer's public message is relayed to the other participants, except addresses that were already recipients of the customer's own email.

The sign-in email is the only message sent to an address that may have no requests; it has no `Reply-To`.
