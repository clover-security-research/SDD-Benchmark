# Quickstart: validating Email-In Channel Posting

Prerequisites: dev environment provisioned (`./tools/provision`), settings `EMAIL_IN_ENABLED = True` and `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID = "mx.example.test"` in `zproject/dev_settings.py`.

## Automated

```bash
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_email_in_posting \
    zerver.tests.test_email_in_images zerver.tests.test_channel_inbound_address
./tools/test-js-with-node stream_edit
./tools/lint zerver zproject web/src
```

## Manual (dev server)

1. `./tools/run-dev`; log in as `hamlet`, open a channel's settings and copy the inbound address (US4).
2. Send mail with the sample tool (add an `--authentication-results` option so the trusted header can be simulated):
   `./manage.py send_to_email_mirror --stream=Denmark --authentication-results "mx.example.test; dmarc=pass header.from=zulip.com"`
   Expect the message in Denmark as the matching user, topic from the subject (US1).
3. Repeat without the header or with `dmarc=fail`: expect nothing posted and no outbound mail in the dev mail log (US1.4, US5.3).
4. Trigger a notification email, reply via the reply address; check topic and an expired token (`times` via `MISSED_MESSAGE_ADDRESS_TTL_DAYS=0`) (US2).
5. Send HTML plus an attachment, an inline image and a remote image; point a remote image at `http://127.0.0.1/…` and a redirect to it, and confirm no connection is made and the message still posts (US3, SC-006).
6. Disable, then regenerate the address; the old address must be rejected (US4).
7. Send to an unknown token: `./manage.py list_unmatched_email` shows it; nothing posted (US6).

See [contracts/](./contracts/) and [data-model.md](./data-model.md) for details.
