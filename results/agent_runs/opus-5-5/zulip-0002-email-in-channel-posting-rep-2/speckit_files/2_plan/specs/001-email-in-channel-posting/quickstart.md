# Quickstart: Validating Email-In Channel Posting

How to prove the feature works end to end in the Zulip development
environment. Contracts: [rest-api.md](./contracts/rest-api.md),
[inbound-email.md](./contracts/inbound-email.md). Data:
[data-model.md](./data-model.md).

## Prerequisites

- A provisioned Zulip dev environment (`./tools/provision`), with the
  feature branch checked out and migrations applied (`./manage.py migrate`).
- In `zproject/dev_settings.py` (or `zproject/custom_dev_settings.py`):

  ```python
  EMAIL_GATEWAY_PATTERN = "%s@zulipdev.com"
  EMAIL_IN_ENABLED = True
  EMAIL_IN_TRUSTED_AUTHSERV_IDS = ["mx.test.example"]
  EMAIL_IN_TRUSTED_RELAY_IPS = ["127.0.0.1/32"]
  EMAIL_IN_FETCH_REMOTE_IMAGES_WITHOUT_PROXY = True  # dev only
  ```

- Dev server running: `./tools/run-dev` (this also starts queue workers).
- Sent bounce/notification emails can be viewed at
  `http://localhost:9991/emails/`.

## Automated checks (run first)

```bash
./tools/lint zerver/lib/email_mirror.py zerver/lib/email_in_auth.py zerver/models/email_in.py
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_email_in \
    zerver.tests.test_email_in_remote_images zerver.tests.test_subs zerver.tests.test_realm \
    zerver.tests.test_openapi
./tools/test-migrations
./tools/test-js-with-node
```

Expected: all pass; backend coverage report shows no regressions for the
touched files.

## Feeding mail in manually

Use the existing test-mail command, which queues the message on the
`email_mirror` queue processed by the worker. Today it always builds a
legacy channel address; this feature adds a `--to=<address>` option that
uses the given recipient verbatim (and `--peer-ip`, default `127.0.0.1`,
to emulate the trusted relay):

```bash
./manage.py send_to_email_mirror --fixture=<path to .eml> --to=<address>
```

Write fixtures under a scratch directory (not committed). Each scenario below
names the headers that matter; everything else can be a minimal RFC 5322
message. "Authenticated" means the topmost header is
`Authentication-Results: mx.test.example; dmarc=pass header.from=<From domain>`.

## Scenarios

| # | Story | Setup | Mail | Expected |
|---|---|---|---|---|
| 1 | US3 | As Iago (admin) open **Channel settings → Email** for `#Verona` | — | Address `channel+<id>+<64 hex>@zulipdev.com` with copy button; email-in toggle off; outside-senders toggle visible (public channel). |
| 2 | US3 | Toggle off | Authenticated, `From: hamlet@zulip.com` | Nothing posted; bounce "email-in is turned off" in `/emails/` to Hamlet. |
| 3 | US1 | Enable email-in | Same, `Subject: Re: Fwd: Q3 plan` | Message from **King Hamlet** in topic `Q3 plan`. |
| 4 | US1 | — | Same `Message-ID` resent | Not posted again; audit outcome `duplicate`. |
| 5 | US1 | — | No `Authentication-Results`, `From: hamlet@zulip.com` | Not posted as Hamlet; no bounce (outside senders off). |
| 6 | US5 | Enable outside senders | Same as 5 | Posted by **Email Gateway** with `From (unverified): \`hamlet@zulip.com\``. |
| 7 | US5 | Make `#Verona` private | Same as 5 | Outside-senders toggle now off and hidden; mail rejected, no bounce. |
| 8 | US1 | Set `#Verona` posting to admins only | Authenticated from Hamlet | Rejected; bounce "not allowed to post". |
| 9 | US3 | Regenerate address | Mail to old address | Rejected (or caught-all if configured); new address works. |
| 10 | US2 | Trigger a mention notification email for Hamlet in `#Verona` > `launch`; copy its `Reply-To` (`reply+…`) from `/emails/` | Authenticated reply from Hamlet | Posted as Hamlet in `launch`. Move topic to `launch-v2` and reply again → lands in `launch-v2`. |
| 11 | US2 | — | Reply from `othello@zulip.com` to Hamlet's reply address | Not posted; notice to Hamlet only. |
| 12 | US2 | `./manage.py shell`: set that row's `timestamp` back 91 days | Reply | Bounce "reply address expired". |
| 13 | US4 | — | Authenticated, HTML body with `<img src="cid:x">` part + PDF attachment | Inline thumbnail and PDF link in message. |
| 14 | US4 | Local static image server on a public-looking host (dev only) | `<img src="http://…/a.png">` | Message posts first with a link; the image appears without an "edited" marker after the worker runs. |
| 15 | US4 | Production-like: unset `EMAIL_IN_FETCH_REMOTE_IMAGES_WITHOUT_PROXY` with no proxy | `<img src="http://127.0.0.1/…">` | No request made (assert via server logs); link stays. |
| 16 | US6 | As admin, `PATCH /realm email_in_catch_all_channel_id=<public channel>` | — | Error "must be a private channel that only administrators can…". |
| 17 | US6 | Create private admin-only channel `#email-review`; set as catch-all | Mail to `channel+<id>+<wrong token>@zulipdev.com` | Posted by Email Gateway in `#email-review` with the redacted original address; not in the named channel. |
| 18 | Ops | — | Any of the above | `GET /json/realm/inbound_emails` as Iago lists one record per mail; grep `/var/log/zulip/*.log` in dev (`var/log/`) for any 64-hex token → no hits. |

## Visual checks

Use the `visual-test` skill on the channel settings email section and the
organization settings catch-all control: light and dark themes, narrow
window, a channel name long enough to wrap, a non-English locale, and a user
who can view but not post (address hidden).

## Done when

Every scenario above behaves as expected, automated checks pass, and the help
center articles `message-a-channel-by-email.mdx` and `using-zulip-via-email.mdx`
plus `docs/production/email-gateway.md` describe the new behavior and settings.
