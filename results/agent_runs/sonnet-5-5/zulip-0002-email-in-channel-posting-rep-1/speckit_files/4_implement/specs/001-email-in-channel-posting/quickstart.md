# Quickstart: Validating Email-In Channel Posting

Prerequisites: provisioned dev environment (`./tools/provision`); in `zproject/dev_settings.py` or `test_extra_settings.py` set `EMAIL_GATEWAY_PATTERN`, `EMAIL_IN_SENDER_ATTRIBUTION_ENABLED = True`, `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID = "mx.example.com"`.

## Automated

```bash
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_thumbnail \
  zerver.tests.test_streams zerver.tests.test_email_notifications zerver.tests.test_openapi
./tools/test-js-with-node stream_edit
./tools/lint zerver web
```

## Manual scenarios (dev server: `./tools/run-dev`; deliver mail with `./manage.py send_to_email_mirror --fixture=…` or the tests' helper)

| # | Scenario | Expected (spec ref) |
|---|---|---|
| 1 | Authenticated mail from a member to the channel address | Posts as member, topic = subject (US1) |
| 2 | Same with forged/absent `Authentication-Results` | Not posted; audit `unauthenticated`; no error email (US1.4, US5.3) |
| 3 | Member without posting permission / non-member of private channel | Refused; error email only to authenticated member, no channel name leak (US1.5, FR-012, US5) |
| 4 | Reply to a notification (fresh, 3 days old, 31 days old, 6th use) | Posts, posts, refused, refused (US2) |
| 5 | HTML + PDF + `cid:` image + public remote image | Formatted text, attachment link, inline image, remote image appears after thumbnail worker runs (US3) |
| 6 | Remote image at `http://127.0.0.1/`, redirect to private IP, DNS-rebinding stub | Not fetched; link kept; message posted (FR-022) |
| 7 | Channel settings: view, copy, disable, regenerate | Disabled/old address rejected immediately (US4) |
| 8 | Same Message-ID twice | One post (FR-013) |
| 9 | 31 mails/hour from one sender | Excess refused and audited (FR-030) |
| 10 | Switch off | Legacy behaviour unchanged (FR-028) |
| 11 | `./manage.py purge_inbound_email` with aged files | Raw mail and old audit rows deleted (FR-032) |

Details of the interfaces: [contracts/](./contracts/); entities: [data-model.md](./data-model.md).
