# Quickstart: Validating Email-In Channel Posting

## Prerequisites

- Provisioned dev environment (`./tools/provision`), `./tools/run-dev`.
- In `zproject/dev_settings.py` (or `zproject/custom_dev_settings.py`): `EMAIL_GATEWAY_CHANNEL_POSTING_ENABLED = True` and `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID = "mx.zulip.example"`.

## Automated checks

```bash
./tools/test-backend zerver.tests.test_email_mirror
./tools/test-backend zerver.tests.test_email_mirror_authentication
./tools/test-backend zerver.tests.test_channel_email_in
./tools/test-backend zerver.tests.test_queue_worker
./tools/test-backend zerver.tests.test_openapi
./tools/test-js-with-node
./tools/lint
```

## Manual scenarios (map to spec stories)

1. **US4**: In channel settings, enable "Allow posting by email"; copy the address; disable; regenerate and confirm the old address no longer posts.
2. **US1**: Pipe a fixture email through the mirror command, with an `Authentication-Results: mx.zulip.example; dmarc=pass header.from=zulip.com` header and a member's `From`:
   `./manage.py send_to_email_mirror --fixture=<fixture> --target=<address>`
   Expect a message from that member with the subject as topic.
3. **FR-006**: Repeat with the header missing or `dmarc=fail`, or with an attacker-added second header with another authserv-id. Expect no post attributed to the member.
4. **US2**: Trigger a missed-message notification (`./manage.py` dev notification flow), reply from the recipient, then from a different sender, then after setting `timestamp` older than 90 days. Only the first posts.
5. **US3/SC-006**: Send emails with an attachment, inline image, public image URL, and URLs targeting `127.0.0.1`, `169.254.169.254`, and a redirect to an internal host; confirm no outbound requests to the latter (assert in tests via a mocked session).
6. **US5/US6**: Send failing mail for each reason; confirm bounce only to authenticated senders; confirm unmatched mail is rejected with a generic 550 and an audit log line in `var/log/email_mirror.log`.

Expected outcomes and decision tables: see
[contracts/inbound-email.md](./contracts/inbound-email.md); schema in
[data-model.md](./data-model.md).
