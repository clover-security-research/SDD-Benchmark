# Contract: Addresses, outbound headers and confirmation email

## Address grammar
```
collection:  <slug>-<token>@<domain>          token = [a-z0-9]{10}
append:      <slug>-<token>+<page>@<domain>   page  = 10-char urlId | full slug ending in -<urlId>
reply:       reply+<threadId>.<mac>@<domain>  mac   = 16-byte HMAC, lowercase base32
```
Matching is case-insensitive. Collection lookup uses `token` only. An unknown or malformed local part is dropped and logged without a team.

## Notification emails (comment created, mentioned, group mentioned)
- Add `Reply-To: <reply address>` when the feature is active for the team (replaces the actor email reply-to; fallback unchanged otherwise).
- `Message-ID` and `References` unchanged.
- A footer hint is not added (kept out of scope for copy).

## Sender resolution
1. Parse the From address (display name ignored).
2. Match `users.email` case-insensitively within the address's team, `suspendedAt IS NULL`, not deleted.
3. No match → outcome `unknown_sender`, nothing sent.

## Outcomes and reasons
| Outcome | Typical reason |
|---------|----------------|
| `filed` | — |
| `added_to_page` | — (or `page_not_found` recorded on a `filed` row) |
| `replied` | `reopened_thread` when applicable |
| `unknown_sender` | no matching active user |
| `address_off` | retired token, collection archived/deleted, workspace feature off |
| `dropped` | `no_access`, `creator_unavailable`, `cannot_comment`, `empty_reply`, `thread_missing`, `bad_token` |
| `failed` | `parse_error`, `processing_error` |

## Confirmation email (`InboundEmailConfirmationEmail`, a `BaseEmail`)
- To: matched user's account email only. Suppressed for automated mail, replies, and unknown senders.
- Content: page title, link, and for appends the paragraph preceding the new section (plain text excerpt, only if the sender can read it).
- Sent from `afterCommit` as non-fatal work.

## Page content layout
Create: title = subject (default "Untitled" when empty, truncated to the title limit), body converted by `DocumentConverter.htmlToProsemirror` (or plain text), attachments appended as file blocks.
Append: heading `<date> – <subject>` (level 2), converted body, file blocks; nothing before it is modified.
