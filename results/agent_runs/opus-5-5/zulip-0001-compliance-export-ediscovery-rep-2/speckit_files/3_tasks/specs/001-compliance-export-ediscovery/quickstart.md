# Quickstart: Validating Compliance Export & eDiscovery

**Feature**: `001-compliance-export-ediscovery`

This guide lists the runnable scenarios that show the feature works end
to end. It does not describe how to implement it. For endpoint shapes,
see [contracts/rest-api.md](./contracts/rest-api.md). For the bundle
layout, see [contracts/bundle-format.md](./contracts/bundle-format.md).
For states and fields, see [data-model.md](./data-model.md).

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`).
  If the environment runs in Vagrant or Docker, run all commands inside
  it.
- In `zproject/dev_settings.py`, or with an environment override for
  tests, set `COMPLIANCE_FEATURES_ENABLED = True`.
- A `compliance_encryption_keys` secret in `zproject/dev-secrets.conf`.
  `./tools/provision` creates one through `generate_secrets.py --development`.
- For the S3 scenario: a local MinIO container reachable over HTTPS,
  with its address range added to
  `COMPLIANCE_DELIVERY_ALLOWED_PRIVATE_RANGES`. (The dev environment
  does not run Smokescreen; production enforcement is covered by
  `test_outgoing_http`-style tests.)
- Dev realm `zulip` users: `desdemona` (owner), `iago` (administrator),
  `hamlet` (member, who becomes the operator), and `othello` and `cordelia`
  (custodians).

## 1. Automated test suites (primary validation)

```bash
./tools/test-backend zerver.tests.test_compliance_role \
                     zerver.tests.test_legal_hold \
                     zerver.tests.test_compliance_export \
                     zerver.tests.test_compliance_delivery \
                     zerver.tests.test_compliance_tokens \
                     zerver.tests.test_compliance_audit_log
# Regression suites touched by the hooks:
./tools/test-backend zerver.tests.test_retention zerver.tests.test_import_export \
                     zerver.tests.test_realm_export zerver.tests.test_delete_unclaimed_attachments zerver.tests.test_message_delete \
                     zerver.tests.test_upload zerver.tests.test_realm zerver.tests.test_users \
                     zerver.tests.test_openapi zerver.tests.test_events zerver.tests.test_home
./tools/test-backend --coverage <the above>   # new files must reach 100% coverage
./tools/lint                                  # includes mypy
./tools/test-js-with-node                     # settings UI control
```

Expected result: every suite passes. `test_openapi` confirms that the
documentation matches the code for every new endpoint. `test_events`
confirms that the new realm setting has an event schema, and that
compliance actions send **no** client events.

## 2. Scenario checklist (maps to spec acceptance scenarios)

Each row is a test case in the suites above. You can also run any of
them by hand with `curl` against `http://zulip.zulipdev.com:9991/api/v1`,
using `-u email:api_key` or `-u email:zcmp_…`.

| # | Scenario | Steps | Expected |
|---|---|---|---|
| US1-1 | Role is empty by default | `GET /compliance/legal_holds` as desdemona and iago | Both get `UNAUTHORIZED_PRINCIPAL` |
| US1-2 | Owner grants the role | `PATCH /realm can_access_compliance_features_group={"new":{"direct_members":[hamlet],"direct_subgroups":[]}}` as desdemona | `success`. A `REALM_PROPERTY_CHANGED` entry appears in `GET /compliance/audit_log` |
| US1-3 | No admin powers | As hamlet: `PATCH /realm`, `DELETE /users/{id}`, `PATCH /streams/{id}` | Each is refused, as for any member |
| US1-4 | Operator cannot change the group | As hamlet: `PATCH /realm` setting | `OrganizationOwnerRequiredError` |
| US1-4b | No subgroup loophole | As desdemona: set the value with `direct_subgroups:[role:administrators]` | Rejected |
| US2-1..3 | Hold preserves content across deletion paths | Hold othello. Othello deletes a message. Iago deletes another. Set realm retention to 1 day and age a third message. Run `./manage.py archive_messages`, then `clean_archived_data` with the clock moved forward by more than `ARCHIVED_DATA_VACUUMING_DELAY_DAYS`, then `delete_old_unclaimed_attachments -f` | All three messages, with their reactions, edits, and attachment files, are still in the `Archived*` tables and in a new export. Users still see all three as gone. Messages from a user who is not held, in the same retention batch, are vacuumed as usual |
| US2-4 / US7-3 | Invisible to the custodian | As othello: `/register`, `GET /users/me`, `GET /export/realm`, single-user export | No hold or compliance data appears anywhere. `test_custodian_cannot_observe_hold` checks responses for matter strings and compliance event types |
| US2-5 | Overlapping holds | Two holds on othello; release one; vacuum | Content is still preserved |
| US2-6 | Release | Release the last hold; vacuum after the delay | Content is removed. The hold release was audited |
| Edge | Hard delete refused | `./manage.py delete_user othello`; `POST /realm/deactivate deletion_delay_days=0` | `LegalHoldActiveError`, with a message about the legal hold |
| US3-1..4 | Scoped, complete export | Seed othello, who has not consented, with public, private, DM, and group DM traffic, edits, reactions, and an attachment, plus one message deleted while held and one out-of-range message. Then `POST /compliance/exports` | `completed`. `manifest.authority == "compliance"`. Counts match the seeded data exactly. The out-of-range message is absent. The preserved deletion is listed in `preserved_deleted_message_ids` |
| US3-3 | Channel-limited | Use `channel_ids=[private_channel]` and `include_direct_messages=false` | Only that channel. No DMs |
| US3-5 | Import fidelity | `./manage.py import compliance-review <downloaded tarball>` into an empty realm | The conversations, authors, timestamps, edit history, reactions, and attachments match. Users have unusable passwords |
| US3-6 | No secrets | Run the bundle checker on the tarball. The test also greps for every user's `api_key` and for `zcmp_` | Nothing is found |
| US3-7 / Edge | Missing attachment | Delete one attachment file from `LOCAL_UPLOADS_DIR` before exporting | `completed`. `excluded_items` lists it with `file_missing_from_storage` |
| US3-8 | Failure | Inject an exception partway through the export (mock) | `failed` with `failure_reason`. Never `completed` |
| Edge | Invalid scope | Inverted range, zero custodians, unknown channel, a custodian from another realm | Each is a 400 error, and no `ComplianceExport` row is created |
| Edge | Empty scope | A custodian with no traffic | `completed`, `manifest.empty == true` |
| US4-1 | S3 delivery | Create an S3 destination pointing at MinIO; export with `destination_id` | The object and the `.manifest.json` sidecar are in the bucket. `delivery_status=delivered`. The audit `destination_summary` has no keys |
| US4-2 | Webhook notice | Point a destination at a local HTTPS receiver (test: `responses` mock) | The body matches [contracts/delivery.md](./contracts/delivery.md). The HMAC verifies. `fetch_url` works once, before it expires, and returns 404 after 15 minutes (use `time_machine`) |
| US4-3 | Retry and give up | The receiver returns 503. Advance the clock and run `./manage.py run_compliance_jobs` repeatedly | Attempts follow backoff. After 24 hours the job is `delivery_failed`, an audit entry is written, and the bundle can still be downloaded |
| US4-4 | SSRF | Destinations `http://…`, `https://127.0.0.1`, `https://169.254.169.254`, `https://10.0.0.5`, and a hostname resolving to RFC1918 (mock DNS) | Each is rejected on save. No connection is attempted. `10.0.0.5` is accepted only when it is in the allowed ranges |
| US4-5 | Credentials never shown | Check `GET /compliance/destinations`, the export object, the audit log, and the captured logs (`assertLogs`) | Secret strings appear nowhere |
| US4-6 | Weekly incremental | Create a weekly schedule; run the cron; add new and edited messages and a held deletion; advance 7 days; run the cron | The second bundle contains only the new, edited, and newly preserved items |
| US5-1..4 | Job management and isolation | List, get, download, and delete as hamlet. Request a job from another realm by ID. Request as iago | Hamlet succeeds. The other-realm ID and a nonexistent ID give byte-identical 404 bodies. Iago is refused |
| US5-5/6 | Delete and expiry | Delete a job. Separately, advance more than 30 days and run `run_compliance_jobs` | The bundle is removed from storage. The row and its audit entries remain. An expiry audit entry is written |
| US6-1 | Token scope | Mint a token. Use it on `GET /messages`, `POST /messages`, `PATCH /realm`, and `POST /compliance/tokens` | All are refused. Compliance export create, poll, and download succeed |
| US6-2 | Token invalidation | Remove hamlet from the group, deactivate hamlet, or revoke the token | The next request fails each time |
| US6-3 | Token audit | Poll status 50 times; create and download once | One polling summary entry (`read_request_count=50`). Separate create, download URL, and fetch entries with `actor.type=="token"` |
| US6-4 | Owner oversight | As desdemona, who is not an operator: `GET /compliance/tokens`, `DELETE` one | Both succeed |
| US7-1/2 | Audit trail | Do one of each action; `GET /compliance/audit_log`; `GET /compliance/audit_log/export` | Every action is present with actor, matter, scope, destination, and time. The NDJSON export matches |
| FR-021 | Ordinary export unchanged | The existing `test_import_export` and `test_realm_export` consent tests | They pass unmodified. No compliance tables or events appear in realm exports |
| FR-036 | Feature off | Set `COMPLIANCE_FEATURES_ENABLED=False` with an active hold | Every `/compliance/*` returns `COMPLIANCE_FEATURES_DISABLED`. The hold still blocks vacuuming |
| SC-008 | Performance | A manual benchmark script, `tools/benchmark-compliance-export` (not part of CI), seeds 100k messages for 5 custodians in the dev database and runs one export | Finishes in under 1 hour on a dev VM. The duration is reported in the PR description |

## 3. Manual UI check

Run `./tools/run-dev` with the flag on. Log in as desdemona and open
**Organization settings → Organization permissions**.

- The **"Who can use compliance features"** control appears. It accepts
  only individual users and is not editable for iago.
- Follow `.claude/skills/visual-test/SKILL.md` for screenshots in light
  and dark themes, and with a long user list.
- With the flag off, the control is absent.
