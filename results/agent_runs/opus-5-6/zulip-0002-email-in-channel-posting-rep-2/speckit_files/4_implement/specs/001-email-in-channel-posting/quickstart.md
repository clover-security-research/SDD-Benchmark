# Quickstart: Validating Email-In

How to show that the feature works once it is built. Expected behavior is defined in the [contracts](contracts/); this file does not repeat it.

## Setup

1. Run `./tools/provision` (new Python dependencies), then `./tools/run-dev`.
2. In `zproject/custom_dev_settings.py`, which Git ignores, set `EMAIL_IN_ENABLED = True`. `EMAIL_GATEWAY_PATTERN` is already set for development.
3. Outgoing emails, including error emails, appear at `http://localhost:9991/emails`.

Real SPF and DKIM need public DNS. Two substitutes:

- **Automated tests** generate DKIM keys, sign messages, and supply DNS answers from fixtures. They never use the network.
- **Manual checks** use `./manage.py send_to_email_mirror`, extended with `--verified`, `--from`, and `--to` (the address being tested). `--verified` works only in development.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_email_authentication
./tools/test-backend zerver.tests.test_email_in
./tools/test-backend zerver.tests.test_email_in_server
./tools/test-backend zerver.tests.test_email_in_images
./tools/test-backend zerver.tests.test_email_in_settings
./tools/test-backend zerver.tests.test_email_mirror   # legacy behavior unchanged
./tools/test-backend zerver.tests.test_message_notification_emails
./tools/test-js-with-node
./tools/lint
```

## Manual scenarios

| # | Do | Expect | Covers |
| - | -- | ------ | ------ |
| 1 | As Iago, turn on email-in for a channel, copy the address, send a verified email as Hamlet | Message from Hamlet, topic from the subject | Stories 1, 2 |
| 2 | Repeat 1 without `--verified` | No message, no error email; activity shows `forged_member_address` | Story 1, SC-004 |
| 3 | Replace the address, then send to the old and new ones | Old refused, new posts | Story 2 |
| 4 | As a user who cannot post, open settings and call `GET .../email_in` | No address in either | FR-004 |
| 5 | Reply to a channel notification, then move the message and reply again | Second reply follows the message | Story 3 |
| 6 | Reply to the same address as another verified user | Refused, general error email | Story 3 |
| 7 | Send a PDF, an embedded image, a public image, and `http://169.254.169.254/x.png` | First three shown; the last is a link, with no request made | Story 4, SC-007 |
| 8 | Send from an address with no account, with outside mail off and then on, including `@**all**` | Refused; then a gateway post, with no notifications | Story 5 |
| 9 | Deactivate the user who enabled outside mail, then repeat 8 | Refused; settings show "Turn on again" | FR-019 |
| 10 | Send as a verified user to a private channel they cannot see, and to a made-up address | Identical error emails apart from the address | FR-036 |
| 11 | Set a catch-all channel and send to `chanel+12@...` | Gateway post showing sender and intended address | Story 7 |
| 12 | Set `EMAIL_IN_ENABLED = False` and repeat 1, then use a generated address | First refused, second posts | FR-048 |

Inspect outcomes with `./manage.py email_in_activity`.

## Suites that prove the security criteria

- **SC-004, forged mail**: SPF pass for another domain; SPF softfail; DKIM by another domain; bad signature; signature with `l=`; replayed mail with the channel absent from `To`; `To` present but unsigned; two `From` headers; two addresses in `From`; a member's address in the display name; a supplied `Authentication-Results` or `X-RcptTo` header. None may appear as a user's post.
- **SC-005, same decision as in the app**: for each combination of role and channel permission, compare the email decision with `POST /messages`.
- **SC-007, image fetching**: private, loopback, link-local, NAT64, and IPv4-mapped addresses; a name resolving to public and private addresses; a name whose answer changes between lookups; a redirect to a private address. Assert on connections attempted, not on the message.
- **SC-008, disclosure**: compare SMTP replies byte for byte across unknown, disabled, archived, and private destinations, and do the same for error emails.

## Before rollout

Send real mail from each design partner's mail system to a staging server, and check the `verification_detail` recorded. This is the only way to confirm that genuine mail passes R1 and R2 of the [research](research.md) often enough to meet SC-002.
