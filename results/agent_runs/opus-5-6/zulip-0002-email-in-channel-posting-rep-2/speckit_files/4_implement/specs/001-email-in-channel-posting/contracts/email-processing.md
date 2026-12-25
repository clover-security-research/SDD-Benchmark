# Contract: Email Processing

## Addresses

`<gateway>` below means the result of applying `EMAIL_GATEWAY_PATTERN`.

| Kind | Local part | Handling |
| ---- | ---------- | -------- |
| Channel | `channel+<digits>+<32 hex>` | This feature |
| Reply | `reply+rt<32 hex>` | This feature |
| Legacy reply | `mm<32 hex>` | Unchanged |
| Legacy generated | `[name.]<token>[.options]` | Unchanged |

New addresses are matched in full, ignoring case. While `EMAIL_IN_ENABLED` is `False`, they are not parsed at all and fall through to the legacy code, which refuses them.

## SMTP replies

At `RCPT`, with the feature on:

| Recipient | Reply |
| --------- | ----- |
| Any address of the new channel or reply form, whether or not it exists | `250` |
| Valid legacy address or `postmaster` | As today |
| Other, with catch-all available and set | `250` |
| Other | `550`, as today |
| New-format recipient after a legacy one, or the reverse | `452 4.5.3` (send separately) |

At `DATA`, for new-format recipients:

| Outcome | Reply |
| ------- | ----- |
| Any destination accepted, dropped, or refused with an error email due | `250` |
| Verification unavailable | `451 4.7.0 Temporary failure, please try again later` |
| All destinations over a rate limit | `451 4.7.0`, same text |
| Everything else | `550 5.7.1 Message refused` |

The `550` text is identical for every cause. The cause is recorded, never returned.

## Decision order

Applied to each destination. The first matching row decides. The worker repeats steps 4 to 12 before posting.

| # | Condition | Result |
| - | --------- | ------ |
| 1 | Automated mail that is not accepted for this destination ([table](../research.md#r11-error-emails)) | Dropped |
| 2 | `From` missing, repeated, unparseable, or holding several addresses; or message exceeds MIME limits | Refused |
| 3 | Verification is `temperror` | Deferred |
| 4 | Address unknown, token replaced, email-in off, channel archived, or organization deactivated | Refused |
| 5 | Reply: sender unverified, or not the notified user's account | Refused |
| 6 | Reply: expired, or message no longer accessible | Refused |
| 7 | `From` matches any account in the organization and sender is unverified | Refused |
| 8 | `From` matches an account that is inactive or a bot | Refused |
| 9 | `From` matches an active human account | Continue as an **attributed post** |
| 10 | No matching account, and outside mail not currently accepted | Refused |
| 11 | No matching account, outside mail accepted | Continue as a **gateway post** |
| 12 | Permission, topic, mention, or content check fails; rate limit reached | Refused |

Accounts are looked up only in the organization that owns the destination, by `delivery_email`, ignoring case. Display names, `Sender`, and `Reply-To` are never used.

For catch-all, step 4 checks that the channel is private and active, and that the server has one organization; steps 9 to 11 always give a gateway post.

## Failure reasons

| Reason | Specific text in error email, if the sender can see the channel |
| ------ | ---- |
| `not_permitted` | You do not have permission to post in this channel. |
| `email_in_disabled` | Posting by email is turned off for this channel. |
| `channel_archived` | This channel has been archived. |
| `topic_not_allowed`, `mention_not_allowed` | The same message as in the app |
| `empty_message` | The email had no text or attachments. |
| `malformed` | The email could not be read. |
| `rate_limited` | Too many emails were sent recently. |
| `reply_expired` | This reply address has expired. Reply in Zulip or from a more recent notification. |
| `processing_failed` | Something went wrong. Please try again. |
| `unknown_address`, `account_inactive`, `outside_mail_not_accepted`, `reply_wrong_sender`, `reply_message_unavailable` | Always the general text |
| `unverified_sender`, `forged_member_address`, `invalid_from` | Never emailed |

`reply_expired` may be shown to the notified user even if they can no longer see the channel, but then without the channel's name.

General text, identical in every other case: "Your email could not be posted. The address may be wrong, or you may not have permission to use it."

## Error email

Sent only if the sender is verified, the mail is not automated, and the sender is within 5 error emails per hour. Contains the reason, the address written to, the channel name when permitted, and the sender's text as plain text, cut at 10,000 characters. No attachments, HTML, or remote content. Headers include `Auto-Submitted: auto-replied` and `X-Auto-Response-Suppress: All`; `From` and the envelope sender are the no-reply address.

## Posted messages

| | Attributed post | Gateway post |
| - | --------------- | ------------ |
| Sender | The user | Email Gateway bot |
| First line | None added | ``**From:** `partner@example.com` (verified)`` or `(unverified sender)` |
| Catch-all second line | n/a | ``**Sent to:** `chanel+12@...` `` with token-like parts redacted |
| Mentions | As in the app | Silent |
| Remote images | Fetched and stored | Plain links |
| Previews of external links | As in the app, unless a remote image was refused | None |

**Topic**: a reply uses the message's current topic. Otherwise the subject, without reply and forward prefixes or unprintable characters. If over 60 characters, it is shortened and `**Subject:**` with the full text is added to the body. If empty, "Email with no subject". Channels that allow only the empty topic get that, with the subject in the body.

**Omitted files**: a final line, such as `*Not included: report.zip (too large)*`.
