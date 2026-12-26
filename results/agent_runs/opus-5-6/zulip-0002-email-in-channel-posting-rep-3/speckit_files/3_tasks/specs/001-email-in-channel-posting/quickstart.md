# Quickstart: Validating Email-In

Expected behaviour is defined in [contracts/smtp.md](contracts/smtp.md) and [contracts/http-api.md](contracts/http-api.md).

## Prerequisites

```bash
./tools/provision
./tools/run-dev
```

In `zproject/dev_settings.py`, set `EMAIL_IN_ENABLED = True` locally.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_email_in zerver.tests.test_email_in_verification \
    zerver.tests.test_email_in_images zerver.tests.test_email_mirror
./tools/test-backend zerver.tests.test_queue_worker zerver.tests.test_events zerver.tests.test_openapi
./tools/test-js-with-node
./tools/test-migrations
./tools/lint
```

Tests work offline: they sign mail with a throwaway key and supply DNS answers directly. `test_email_mirror` must pass without edits to its expectations, which demonstrates FR-003.

| Test group | Shows |
| --- | --- |
| Verification matrix: missing, broken, misaligned, `l=`, stale, repeated headers, forged `Authentication-Results`, replay to another channel | SC-004 |
| Email and in-app result for each privacy, posting permission, topic policy and role | SC-005 |
| Identical reply, notice and record handling for each `not_accepted` cause | FR-035 |
| Outgoing mail and records for each refusal | SC-008 |
| Image fetches always use the proxy, and stop when it is off | FR-027, with the staging check below |

## Development walkthrough

`send_to_email_mirror` gains an `--email-in` option that signs a message as a given development user and submits it to the receiving code.

1. As Iago, open a channel's settings and turn on **Allow posting by email**. An address appears.
2. Send to it as Hamlet: `./manage.py send_to_email_mirror --email-in --from hamlet@zulip.com --to <address> --subject "Q3 plan" --body "Hello"`. Hamlet's message appears in topic "Q3 plan".
3. Repeat with `--no-sign`. Nothing is posted and `/emails` shows no new email.
4. Send as Hamlet to a private channel he is not in, then to a made-up address. The two notices at `/emails` have the same wording.
5. Replace the address and send to the old one. It is refused.
6. Send from `partner@example.com` with external senders off, then on. The second is posted by the Email Gateway bot, showing the address.
7. Turn email-in off and repeat step 2. It is refused.

Check the interface against `.claude/rules/ui-testing.md` using the `visual-test` skill.

## Staging checks

These need real mail and a production-style install, and cannot be covered by offline tests.

1. **Providers**: send from Gmail, Google Workspace, Microsoft 365 with DKIM enabled, Fastmail and each design partner's domain. Record which signatures cover `To`.
2. **Unverified mail**: send with a forged `From` from another server. The sending server receives `550 5.7.1`.
3. **Polling**: repeat step 1 with an IMAP mailbox, with and without `EMAIL_IN_TRUSTED_AUTHSERV_IDS`.
4. **Internal images** (SC-006): through the installed Smokescreen, send images at `127.0.0.1`, `10.0.0.1`, `169.254.169.254`, `[fd00:ec2::254]`, `100.100.100.200`, `192.0.0.192` and `168.63.129.16`; a public URL redirecting to each; and a name that alternates between public and private answers. Capture traffic to confirm that no connection is made.
5. **Timing** (SC-003): 95% of messages without remote images appear within 1 minute while slow image mail is being processed.
