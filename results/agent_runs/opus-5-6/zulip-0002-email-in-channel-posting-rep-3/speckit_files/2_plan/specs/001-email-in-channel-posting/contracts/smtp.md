# Contract: Receiving Email

Applies when email-in is enabled on the server. Otherwise every address behaves as it does today.

## Address classes

`gateway(x)` is `x` placed in `EMAIL_GATEWAY_PATTERN`. Separators may be `+` or `.`; case is ignored.

| Class | Form | Handling |
| --- | --- | --- |
| Existing | `gateway(mm<32 hex>)`, or any address with a known generated-address token | Unchanged |
| Channel | `gateway(channel+<digits>+<26 base32>)` | New |
| Reply | `gateway(reply+<26 base32>)` | New |
| Malformed | First component `channel` or `reply`, but not matching the above | New: refused, never collected |
| Unrecognized | Any other gateway address | New: refused or collected |

`postmaster` is unchanged. Addresses outside the gateway are refused at `RCPT TO` as today.

## SMTP replies

| Stage | Condition | Reply |
| --- | --- | --- |
| `RCPT TO` | First recipient, any class above except Existing | `250` |
| `RCPT TO` | Existing | As today |
| `RCPT TO` | Different handling (new or existing) from the first recipient | `452 4.5.3 Send to this recipient separately` |
| `RCPT TO` | Delivering IP over its limit | `451 4.7.0` |
| `DATA` | Message over the size limit | `552` |
| `DATA` | Unverified | `550 5.7.1 Sender could not be verified` |
| `DATA` | Verification temporarily unavailable, or it timed out | `451 4.7.5` |
| `DATA` | Sender or organization over a limit | `451 4.7.0` |
| `DATA` | Record or queue write failed | `451 4.3.0` |
| `DATA` | Verified | `250` |

Replies never depend on whether a channel, token or account exists. The one exception is the organization limit, which applies only to a sender whose mail would otherwise be accepted.

When polling, a `451` leaves the message in the mailbox, and a `550` is recorded without a response.

## Worker order

1. Lock the record; stop if it is final.
2. Drop automated mail ([research.md](../research.md), R14).
3. Resolve the target: feature available, organization active, token valid, channel enabled and not archived; or reply address valid.
4. Resolve the sender in that organization. A deactivated account is refused.
5. For replies: the sender is the issued user, the address has not expired, and they can read the message. Use its current channel and topic.
6. For external senders: allowed by a user who is active and can still post.
7. Run `check_message` with placeholders for files and images.
8. Move to the slow queue if needed.
9. Fetch remote images and upload files.
10. In one transaction: lock the record, repeat steps 3 to 7 with the final content, send, and store the outcome. On refusal, delete the uploads.

No file is stored and no image is fetched before step 9.

## Refusal reasons

| Code | Told to a verified sender |
| --- | --- |
| `unverified` | Nothing |
| `not_accepted` | "The address may be wrong or no longer in use, or you may not have permission to post there." |
| `not_permitted` | The posting rule that failed. May name the channel |
| `reply_expired` | The address has expired; reply in Zulip |
| `empty` | The email had no text or files |
| `malformed` | The email could not be read |
| `processing_error` | Something went wrong; try again |

- `not_accepted` covers an unknown channel, wrong or replaced token, disabled email-in, archived channel, inaccessible channel, unknown reply address, a reply from someone else, a deactivated account, and external senders not being allowed.
- `not_permitted` requires that the sender is a member who can currently see the channel, and that the token is valid and email-in is on.
- `reply_expired` requires that the sender is the issued user.

## Notice

Sent to the verified `From` address only, with `Auto-Submitted: auto-replied` and `X-Auto-Response-Suppress: All`. Contains the reason, the original subject (one line, truncated), the time received and a next step. Never contains the body, file names, a token or the address used.

Not sent for: unverified, automated, bulk or duplicate mail; delivery reports; or beyond 10 per recipient per hour.

Collected mail sends its own version, saying that it was not delivered as addressed.
