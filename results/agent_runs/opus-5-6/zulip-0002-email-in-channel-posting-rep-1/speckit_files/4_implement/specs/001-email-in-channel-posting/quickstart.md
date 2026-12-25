# Quickstart: Validating Email-In

How to show that the feature works end to end. Formats and replies are in [contracts/](./contracts/); fields are in [data-model.md](./data-model.md).

## Setup

```bash
./tools/provision
./manage.py migrate
```

In `zproject/dev_settings.py` (do not commit), set `EMAIL_IN_ENABLED = True`. Then:

```bash
./tools/run-dev
./manage.py email_server --listen 127.0.0.1:2525   # second terminal
```

SPF is not evaluated for `127.0.0.1`, so local mail must be DKIM-signed. The automated tests supply signed mail and fake DNS. For manual tests, sign with a domain you control that publishes a DKIM key, and give the test user an address there.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_email_mirror     # must pass unmodified
./tools/test-backend zerver.tests.test_email_in zerver.tests.test_email_in_verification \
    zerver.tests.test_email_in_images
./tools/test-backend zerver.tests.test_message_notification_emails zerver.tests.test_events \
    zerver.tests.test_realm zerver.tests.test_channel_permissions zerver.tests.test_audit_log
./tools/test-js-with-node
./tools/lint
```

## Scenarios

| # | Do this | Expect |
|---|---|---|
| 1 | As an administrator, turn on email-in for the organization and a channel, then copy the address | Address contains the channel ID, not its name; takes under a minute |
| 2 | Send signed mail to it with subject "Q1 plan" | Message by that user in topic "Q1 plan"; row is `posted` with no raw content |
| 3 | Send the same mail with an altered `From`, body or `To` | `550`; no message, upload, image request or email |
| 4 | Send scenario 2's exact bytes again | `250`; no second message; row is `duplicate` |
| 5 | Send with an unknown token, and unsigned, to valid and invalid addresses | Unsigned replies are identical; signed senders get the generic notice |
| 6 | Remove the user's posting permission and send | Not posted; notice names the channel only if they can access it |
| 7 | Replace the address | Old one refused at once; new one works |
| 8 | Trigger a channel notification email and reply as its recipient | Reply posted in the message's current topic, without quoted text |
| 9 | Reply to it from another account, then after expiry (move the clock in a test) | Neither is posted |
| 10 | Send an attachment, an embedded image without a filename, and an oversize file | First two render; the oversize email is refused whole |
| 11 | Send HTML with one public image, one at `169.254.169.254`, and one redirecting to `127.0.0.1` | Text appears at once; the public image follows; the others stay as text, with no request reaching them |
| 12 | Send from an address without an account, before and after allowing external senders | Refused, then posted by Email Gateway with the address shown; `@**all**` notifies nobody |
| 13 | Set a private catch-all, then send to `helpdesk@<gateway>` as a member and as an outsider | Member's mail appears there and they are told; the outsider's is refused |
| 14 | Turn off `EMAIL_IN_ENABLED` and restart | New-style addresses refused; legacy addresses and replies work |
| 15 | Force a processing error, then run `retry_inbound_email` | Row is `failed` with raw content kept, then `posted` with it cleared |

## Interface check

Use `/visual-test` on channel settings and organization settings as an administrator, a member who can post, and a guest, in light and dark themes and at narrow width. A member must see the address but be unable to change anything.
