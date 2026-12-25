# Contract: Inbound Mail and Delivery Notices

## Addresses

| Kind | Local part (inserted into `EMAIL_GATEWAY_PATTERN`) |
|---|---|
| Channel | `channel+<channel_id>+<token>` |
| Reply | `reply+<token>` |
| Legacy channel, legacy reply | Unchanged |

`<token>` is 26 characters from `a-z2-7`. `.` may replace `+`, and letter case is ignored. No options, such as `.show-sender`, are accepted.

## SMTP replies for new-style recipients

| Stage | Condition | Reply |
|---|---|---|
| RCPT | Well-formed, feature on | `250` whether or not the target exists |
| RCPT | A second new-style recipient, or a mix with legacy recipients | `452 4.5.3 Too many recipients` |
| RCPT | Source over its unverified-mail limit | `450 4.7.1` |
| DATA | Verified and stored, or already received | `250` |
| DATA | Not verified, ambiguous author, or replay check failed | `550 5.7.26` with one fixed text |
| DATA | Verification could not be completed | `451 4.4.3` |
| DATA | Sender or organization over its limit | `450 4.7.1` |
| DATA | Larger than the size limit | `552` |

The fixed text is: `This message could not be verified as coming from its From address. See <help URL>`. It is the same for every cause and never mentions accounts or channels. The precise cause is only logged.

Catch-all candidates are accepted at RCPT only if the host's organization has a catch-all; otherwise they get today's `550 5.1.1`. The remaining stages are the same as above.

For polled mailboxes, `550` means dropped and logged, and `450` or `451` means left for the next poll.

## Account and target outcomes

| Verified author | Channel address | Result |
|---|---|---|
| Active human account | May post | Posted as the user |
| Active human account | May not post | Refused |
| Deactivated, bot, mirror dummy or imported stub | Any | Refused |
| No account | External senders on, authorizer may post | Posted by the Email Gateway bot, starting with **From:** and the verified address |
| No account | Otherwise | Refused |

## Notices

Subject: `Your message was not delivered: <original subject>`. Sent from the no-reply address with `Auto-Submitted: auto-replied` and `X-Auto-Response-Suppress: All`.

| Reason code | Shown to the sender | Channel named? |
|---|---|---|
| `unknown_target`, `channel_disabled`, `archived`, `no_access`, `external_not_accepted`, `external_authorizer_invalid`, `account_ineligible`, `reply_wrong_sender`, `original_inaccessible` | The address isn't valid, or you don't have permission to post there. Check the address with the person who gave it to you, or post in Zulip. | Never |
| `cannot_post`, `cannot_create_topic`, `topic_not_allowed`, `mention_not_allowed` | The app's own error, with a suggestion | Yes |
| `reply_expired` | This reply address has expired. Reply in the Zulip app. | Never |
| `original_deleted` | The original message was deleted. Post in the Zulip app. | Never |
| `attachment_too_large`, `quota_exceeded` | The limit that was exceeded, and to resend smaller files or a link | Yes |
| `empty` | The email had no text or attachments | Yes |
| `caught` | Your message didn't reach a channel. An administrator can see it. | Never |
| `processing_error` | A problem on our side. Try again later. | Never |
| `automatic_reply` | No notice | – |

- "Yes" applies only if the sender has an account with content access to the channel; otherwise the first row's text is used. That includes `cannot_post` and `quota_exceeded` for external senders.
- `reply_expired` and `original_deleted` are used only when the verified author is the notification's recipient; otherwise `reply_wrong_sender`.
- An excerpt of up to 500 characters is included only for account holders, from the text they wrote. Gateway addresses are removed from the subject and excerpt.
- At most one notice is sent per email, and 5 per hour per recipient. None is sent for automatic mail.
