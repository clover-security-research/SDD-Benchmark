# Contract: Addresses, headers and emails

## Collection address
`<collection-slug>-<token>@<INBOUND_EMAIL_DOMAIN>`, token = 10 chars `[a-z0-9]` from a CSPRNG. Append form: `<local-part>+<page>@<domain>` where `<page>` is the URL id (10 chars) or the full slug (`title-urlId`). Plus-suffix is stripped before address lookup; malformed suffix means page not found.

## Reply address
`reply+<thread-token>@<INBOUND_EMAIL_DOMAIN>`; token = base64url(thread id) + `.` + 16-char HMAC tag. Same for all recipients of a thread. Added as `Reply-To` on comment-created, comment-mentioned and group-mention notification emails only when the feature is active and the team setting is on (re-checked in `beforeSend`). Today `replyTo` is the actor email when permitted; the reply address takes precedence when active. `Message-ID` and `References` are unchanged.

## Confirmation email (`EmailFiledEmail`)
To: the sender's Outline account email only. Contents: page title, link, omission note for skipped attachments, and for appends the paragraph above the new section (only if the sender can read the page). Not sent to automated senders, unknown senders, dropped or failed messages. Suppressed in `beforeSend` when the sender is missing or suspended.

## Page output
- Title: subject with Re:/Fwd: kept, truncated to max title length.
- New page: published, top-level, creator = sender (can create) or address owner fallback (viewer, unverified); header "Sent by <sender> via email" from `sourceMetadata.email`.
- Append: `## <date> – <subject>` heading, converted body, file blocks; existing content unchanged.
