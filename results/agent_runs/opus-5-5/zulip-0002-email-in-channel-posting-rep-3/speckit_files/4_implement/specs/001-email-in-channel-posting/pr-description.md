# [ai] email_mirror: Add email-in channel posting.

Draft PR description (not yet opened).

This adds email-in channel posting to the incoming email gateway, behind
the new `EMAIL_IN_ENABLED` server setting (default off). With it on:

- Emails to a channel from a verified sender who is an active member of
  the channel's organization are posted as that member, with their
  permissions. Senders are verified with the gateway's own DKIM/SPF
  checks (local delivery) or a trusted upstream `Authentication-Results`
  header (`EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS`), with relaxed DMARC
  alignment.
- Emails that can't be attributed follow a per-channel policy: post as
  the address's sender with an unverified label, or don't post.
- Channel addresses use `channel+<id>+<token>`, can be regenerated, and
  can be turned off per channel. Legacy addresses keep working.
- Notification reply addresses use `reply+<token>`, expire, can be
  revoked, re-check access, and follow moved messages.
- `cid:` images are uploaded in place; remote images are fetched in the
  background through Smokescreen and stored as uploads.
- Verified, non-automated senders get rate-limited delivery-failure
  notices.
- An optional private catch-all channel receives misaddressed email.

With `EMAIL_IN_ENABLED` off, behavior is unchanged, except that
RCPT-time rejections now use a generic message, and gateway addresses
are redacted in the SMTP server's logs.

## Review items for maintainers

1. Trust model for sender verification: new `dkimpy` and `pyspf`
   dependencies; relaxed alignment without requiring a DMARC record;
   trusting only the topmost header for IMAP setups.
2. Rewriting message content for remote images without edit history
   (`do_update_message_content_for_email_images`).
3. Catch-all realm resolution on multi-realm servers.
4. Migrations on `zerver_stream` and `zerver_realm` (`db_default`).
5. DM reply hardening: expiry and `From` mismatch also apply to DM
   replies.
6. UI placement and copy for the new channel, organization and account
   settings.
7. Reply-token expiry is a server setting, not a realm setting.

## How changes were tested

- Backend: new `test_email_mirror_authentication`,
  `test_email_mirror_bounce` and `test_email_mirror_remote_images`, and
  new classes in `test_email_mirror` (grammar, routing, attribution,
  replies, attachments, catch-all, bounces, log redaction). 100%
  coverage of `zerver/lib/email_mirror*.py` except the SMTP server's
  async paths (exercised by the existing handler tests).
- API: `test_subs`, `test_channel_fetch`, `test_users`, `test_events`,
  `test_home`, `test_openapi`.
- Web: node tests, and Puppeteer screenshots of the new settings in
  light, dark and narrow layouts, plus saving each setting.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
