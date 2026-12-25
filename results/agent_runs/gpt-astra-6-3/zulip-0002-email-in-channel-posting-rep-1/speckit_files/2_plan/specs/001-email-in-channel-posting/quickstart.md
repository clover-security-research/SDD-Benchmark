# Validate email-in after implementation

Use a disposable provisioned development checkout with PostgreSQL, Redis, RabbitMQ, local uploads and captured outbound mail. From the repository root run `./tools/provision` for initial setup, then `./manage.py migrate` and `./tools/run-dev`. Run these checks in another shell. The email_in module is proposed coverage to be added during implementation.

```bash
./tools/test-backend zerver.tests.test_email_in
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_email_notifications
./tools/test-backend zerver.tests.test_upload zerver.tests.test_thumbnail
./tools/test-js-with-node
./tools/lint
```

## End-to-end setup

Use two test realms with overlapping mailbox membership, separate gateway hosts, an admin, a member, a restricted #email and two private channels. Connect the local trusted adapter and capture transport from the implementation fixtures. Use its receipt and verification metadata with real MIME fixtures through the queue. Run workers and inspect the resulting timeline, captured returns and [delivery events](data-model.md). Never use production mailboxes. Follow the [contract](contracts/email-in.md) for addresses and management requests.

| Exercise | Expected evidence |
| --- | --- |
| Start with defaults, enable EMAIL_IN_ENABLED and the test realm, copy both addresses, enable one and rename it. Check narrow and wide layouts, dark and light themes and unauthorized views. | Stable distinct addresses, independent toggles, no secret visible to unauthorized users. |
| Send verified mail with subject “ Launch dates ”, then replay concurrently with the same receipt and simulate a worker restart after commit. | One attributed post in Launch dates, one rate charge. Distinct receipts across channels exhaust the shared limit and resume after reset. |
| Pause the worker, disable or archive the target, remove membership or restrict new topics, then resume. Try blank and invalid subjects, multiple From values, ambiguous hosts and conflicting recipients. | Normal empty-topic policy, no unauthorized send or recovery, safe recorded failures. |
| Grant one external mailbox, send there and elsewhere, revoke and repeat. Test an approved service and an unmatched sender. | Distinct external author only within grant, no login or seat increase even across a five-guest boundary. |
| Capture grouped and separate notifications, advance time weeks, edit subjects and reply twice with fresh receipts. Rename topic, then move or delete source. Try forwarding to another user. | Last included message supplies context, current topic followed, moved/deleted and mismatched replies rejected. Legacy mirror and DM fixtures unchanged. |
| Send multipart alternatives, PDF, cid and hosted images including approved internal, unavailable and blocked redirect fixtures. Compare with direct uploads as member and outsider. | One formatted body, identical downloadable bytes, equivalent previews and access, placeholders in position for failures. |
| Send unknown alias, invalid token, oversized mail, malformed mail and automated return. Remove review access and retry with fresh receipts. | Only unknown authorized alias recovers once. Check ordinary move permissions, one safe confirmation or error where eligible, limit details, excerpt at most 500 characters, no loops or private details. |
| Advance fixture clock past seven days and run scheduled purge. | No originals remain, unknown-realm originals discarded immediately after processing. Audit contains every outcome without content or tokens. Posts and files survive. |

## Pilot acceptance

For Acme Freight, Helioscale and Larksfield Capital track the first 30 days from Cloud launch. Confirm each enables a channel and receives an attributed post. Have one participant per organization post and reply unaided and confirm author and topic clarity. Reconcile distinct eligible ingress receipts against committed author, channel, topic and timestamp after each 24-hour window. Include missing and processing failures in the denominator, report recovery separately and require at least 98% exactly once on time. Require all supported file and preview comparisons to pass, zero unauthorized posts or disclosures and an outcome for every failure.
