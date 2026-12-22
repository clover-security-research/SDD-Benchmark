# Quickstart: Validating Email-In Channel Posting

This guide shows how to prove the feature works end to end in the Zulip
development environment. For behavior details, see
[contracts/inbound-email.md](contracts/inbound-email.md),
[contracts/rest-api.md](contracts/rest-api.md),
[contracts/bounce-notice.md](contracts/bounce-notice.md) and
[data-model.md](data-model.md).

## Prerequisites

- A provisioned Zulip dev environment. Run `./tools/provision` after
  the `dkimpy`/`pyspf` dependency commit lands.
- The dev settings already set `EMAIL_GATEWAY_PATTERN`. Check with
  `./manage.py shell -c "from django.conf import settings; print(settings.EMAIL_GATEWAY_PATTERN)"`.
- Add these to `zproject/dev_settings.py` locally (do not commit them):

  ```python
  EMAIL_IN_ENABLED = True
  EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS = ["dev.zulip.test"]
  ```

  In the dev environment, fixtures prove verification with
  `Authentication-Results: dev.zulip.test; dmarc=pass header.from=zulip.com`.
  Built-in DKIM/SPF is covered by unit tests with mocked DNS.

## 1. Automated tests (the primary gate)

```bash
./tools/test-backend zerver.tests.test_email_mirror \
    zerver.tests.test_email_mirror_authentication \
    zerver.tests.test_email_mirror_bounce \
    zerver.tests.test_email_mirror_remote_images \
    zerver.tests.test_channel_fetch zerver.tests.test_subs \
    zerver.tests.test_realm zerver.tests.test_events \
    zerver.tests.test_message_notification_emails \
    zerver.tests.test_queue_worker zerver.tests.test_openapi
./tools/test-backend --coverage zerver.tests.test_email_mirror   # must stay at 100% for email_mirror*.py
./tools/test-js-with-node
./tools/test-migrations
./tools/lint
```

The suites must cover each of the following:

| Scenario | Spec | Expected |
|----------|------|----------|
| `From` verified through a trusted `Authentication-Results` header, for an active member who can post | US1-1, FR-010 | Posted as the member, with topic = subject and client `ZulipEmailGateway` |
| Forged `From`: no header, an untrusted `authserv-id`, a trusted id that is not topmost, `dmarc=fail`, or a misaligned `header.d` | US1-2, SC-003 | Never attributed. Fallback post with `**From (unverified):**`, or rejected under the `reject` policy |
| Verified, but the member can't post (admins-only channel) | US1-3, SC-004 | Nothing posted. One `permission_denied` bounce queued, with no channel name in it |
| `From` matches a user in another realm, a deactivated user, a bot, or a mirror dummy | US1-5, FR-013 | Treated as unknown and the fallback path is used |
| Realm attribution off | FR-012 | Fallback path |
| `channel+<other_id>+<valid token>` | FR-005 | `address_not_accepting_mail`, or catch-all if applicable |
| Legacy `slug.token.show-sender` address and legacy `mm…` reply address | FR-003 | Work exactly as before |
| `EMAIL_IN_ENABLED = False` | FR-001 | Every existing `test_email_mirror` test passes unchanged, and no new behavior is observed |
| Reply to a channel notification, after the topic was moved | US2-1, US2-2 | Posted as the token user in the current topic |
| Reply after losing access, after expiry, after revocation, with a deleted message, or as a deactivated user | US2-3, US2-4, FR-023 | Not posted. Bounce rules apply, and the wording reveals nothing |
| Reply with a verified `From` different from the token user's | US2-5, FR-022 | Not posted, no bounce |
| PDF attachment, `cid:` inline image, oversized attachment | US3-1, US3-2, US3-5 | Uploaded and linked, image inline at its position, "too large" note added |
| Remote image to a public host (mocked) or to 127.0.0.1, 10/8, 169.254.169.254, `[::1]`, a DNS name resolving to a private IP, or a redirect to a private IP | US3-3, US3-4, SC-005 | Public: uploaded and the content updated. All others: zero fetches, and the link is kept |
| Bounce suppression: unverified sender, `Auto-Submitted`, `multipart/report`, `<>` envelope, rate limit hit | US5-2, US5-4, SC-008 | No bounce. The outcome is logged |
| Unknown, revoked and disabled addresses | US5-3, FR-031 | Identical bounce text |
| Catch-all: disabled, enabled, public channel rejected, rate limit hit | US6 | Dropped, or posted by the Email Gateway bot, or a `400` error, or dropped, respectively |
| Logs contain no full tokens | FR-038 | `assertLogs` output contains no 32-hex token |

## 2. Manual end-to-end check in the dev server

1. Run `./tools/run-dev`, then log in as Iago (an admin).
2. Go to **Channel settings → #Denmark → General**. Confirm that **Allow
   posting by email** is on, then open the email address modal.
   - The address looks like `channel+<id>+<hex>@…`.
   - **Copy** works.
   - **Regenerate address** changes the address.
   - Expected time to do this: well under a minute (SC-009).
3. Send a verified email as Hamlet, using the existing mirror command
   with a fixture that contains the trusted header:

   ```bash
   ./manage.py send_to_email_mirror --fixture=zerver/tests/fixtures/email/<verified_fixture>.txt --stream=Denmark
   ```

   **Expected**: a message from **King Hamlet** (not the Email Gateway
   bot) in `#Denmark`, in the subject's topic.
4. Repeat with a fixture that has no `Authentication-Results`.
   **Expected**: the message is posted by the address's fallback sender
   and starts with `**From (unverified):**`.
5. Set **Unverified senders → Reject** and repeat step 4.
   **Expected**: nothing is posted, and `var/log/email_mirror.log` has an
   `outcome=rejected_unverified_sender` line.
6. Turn **Allow posting by email** off and repeat step 3.
   **Expected**: nothing is posted, and the log says
   `address_not_accepting_mail`.
7. Under **Organization settings**, set the catch-all channel to a
   private channel, and check that choosing a public channel is rejected.
   Send to `channel+<Denmark id>+<wrong hex>@…`.
   **Expected**: the email is posted in the catch-all channel by the
   Email Gateway bot, with the token redacted in `**To:**`.
8. Open the outgoing emails at `/emails/` in dev. Check:
   - a channel message notification's `Reply-To` is `reply+<hex>@…`;
   - the bounce emails from steps 3 and 6 (when they apply) contain no
     channel names.
9. Under **Account & privacy**, use **Revoke email reply addresses**.
   **Expected**: a previously issued `reply+…` address now gives a
   `conversation_unavailable` outcome.

For UI changes, run the visual-test skill on the modal, the channel
settings toggles and the organization settings dropdown, in light and
dark themes and at narrow widths.

## 3. Documentation check

- `starlight_help/src/content/docs/message-a-channel-by-email.mdx` and
  `using-zulip-via-email.mdx` describe the address format, attribution
  and verification, the unverified-sender policy, reply-by-email, and
  catch-all.
- `docs/production/email-gateway.md` documents:
  - `EMAIL_IN_ENABLED`;
  - `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS`;
  - the rate limits;
  - the requirement for an outbound proxy before remote images are
    fetched.
- `./tools/test-help-documentation` passes.
