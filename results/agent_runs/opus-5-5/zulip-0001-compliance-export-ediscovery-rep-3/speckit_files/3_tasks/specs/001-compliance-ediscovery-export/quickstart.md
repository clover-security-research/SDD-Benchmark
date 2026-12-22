# Quickstart: Validating Compliance Export & eDiscovery

This guide proves the feature works end to end in the Zulip development
environment. Endpoint shapes are in [contracts/rest-api.md](./contracts/rest-api.md),
the bundle layout is in [contracts/bundle-format.md](./contracts/bundle-format.md),
and fields are in [data-model.md](./data-model.md).

## Prerequisites

- A provisioned Zulip dev environment (`./tools/provision`), with the branch rebased
  on `upstream/main`.
- `COMPLIANCE_FEATURES_ENABLED = True` and `COMPLIANCE_DELIVERY_ALLOW_UNPROXIED = True`.
  Both are set in `zproject/dev_settings.py` and `zproject/test_settings.py`.
- Migrations applied: `./manage.py migrate`.
- Dev server running: `./tools/run-dev`, with the queue workers.
- Optional, for delivery: a local MinIO container and a webhook receiver (e.g.
  `python3 -m http.server` behind TLS, or a test HTTPS endpoint). Add their
  addresses to `COMPLIANCE_DELIVERY_ALLOWED_ADDRESSES`.

## 1. Automated test suites (primary validation)

```bash
./tools/lint zerver/ zproject/ web/src/ puppet/
./tools/test-backend zerver.tests.test_compliance_permission \
                     zerver.tests.test_legal_holds \
                     zerver.tests.test_compliance_export \
                     zerver.tests.test_compliance_delivery \
                     zerver.tests.test_compliance_tokens \
                     zerver.tests.test_compliance_audit_log
./tools/test-backend zerver.tests.test_retention zerver.tests.test_import_export \
                     zerver.tests.test_upload zerver.tests.test_users \
                     zerver.tests.test_realm zerver.tests.test_openapi
./tools/test-backend --coverage   # must keep 100% on the new modules
./tools/test-js-with-node
```

Expected: all pass, and coverage is complete for `zerver/lib/compliance*.py`,
`zerver/lib/legal_holds.py`, `zerver/actions/compliance*.py`, and
`zerver/views/compliance.py`.

The scenarios each suite must cover map to the spec as follows:

| Suite | Must demonstrate | Spec |
|---|---|---|
| `test_compliance_permission` | Defaults to nobody on new realms and after migration. Only owners can change it. Named or role groups are rejected. Operators get 403 on admin endpoints. Admins and owners without membership get 403 on compliance endpoints. The switch off gives 404. Removal or deactivation is effective immediately. The setting is only in owners' `/register`. | US1, FR-001–006 |
| `test_legal_holds` | Create, list, and release holds. Delete a custodian's message, then advance time past `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` and run `clean_archived_data`: the held rows survive in a `LEGAL_HOLD` transaction and unheld rows in the same source transaction are vacuumed. Retention archiving behaves exactly as before. Two holds plus releasing one keeps the content preserved. Releasing the last hold followed by vacuum removes it. Attachment removal preserves the file. `do_delete_user` is refused. No hold info appears in the custodian's `/register`, events, or their own user export. | US2, FR-007–013 |
| `test_compliance_export` | A fixture custodian with consent off, plus public, private, DM, and group-DM messages, edits, a move, reactions, an attachment, and a deleted-while-held message. The bundle contains exactly the scoped ids. The `channel_ids` and `include_direct_messages` rules hold. Inclusive range boundaries work. The secrets scan finds nothing. `import_realm` into a new subdomain succeeds and messages render. The manifest has correct counts and lists an injected missing file in `omitted_items`. An empty scope succeeds. The feature switch off mid-run gives `cancelled`. | US3, FR-014–024 |
| `test_compliance_delivery` | Webhook POST body, headers, and HMAC. No message content in the body. Credentials are never in responses, logs, or audit. Retry ladder up to final failure (mocked `requests`/boto3, using `time_machine`). Loopback, private, link-local, and metadata destinations are refused at config time, and a 3xx redirect counts as a failure. Delivery uses the proxy settings. Schedules: an incremental cutoff exports only new or edited content. The creator losing the role gives `suspended`, and another operator's confirm reactivates it. | US4, FR-025–032 |
| `test_compliance_tokens` | Token shown once and stored hashed. Works on compliance endpoints. 401 on `/messages`, `/users`, `/realm`, and `/register`. Revoked by its owner or an organization owner. Auto-revoked on role loss or deactivation. A token cannot mint tokens. | US7, FR-043–046 |
| `test_compliance_audit_log` | One entry per action, for session, API key, and token credentials. Polling and GET requests create none. Filters work. The NDJSON export works. Model update or delete raises. The cross-realm matrix gives identical responses for other-realm and nonexistent ids on every endpoint. | US5, US6, FR-033–042, SC-005, SC-007 |

## 2. Manual end-to-end walkthrough (dev server)

Use `iago` (owner) and `hamlet` (member) in the `zulip` dev realm. `$ZULIP` is
`http://localhost:9991`, and auth is `-u email:api_key`, with keys from
`./manage.py print_initial_password` or `/devtools`.

1. **Grant the role.**
   - As `iago`, go to Organization settings → Organization permissions → "Who can
     manage compliance" and add `hamlet`. Or use
     `PATCH /api/v1/realm` with
     `can_manage_compliance_group={"new":{"direct_members":[<hamlet_id>],"direct_subgroups":[]}}`.
   - Expect: `GET /api/v1/compliance/capabilities` as hamlet returns
     `can_manage_compliance: true`.
   - Expect: `PATCH /api/v1/realm` as hamlet returns 400 or 403.
2. **Place a hold.** As hamlet, `POST /api/v1/compliance/holds` with
   `matter_id=LIT-2027-014` and `custodian_ids=[<cordelia_id>]`.
   - Expect: `status: active`.
   - Expect: cordelia's web UI shows nothing new.
3. **Delete held content.** As cordelia, send a DM to othello, then delete it.
   - Expect: it is gone from both users' views.
   - Expect: in `./manage.py shell`,
     `ArchivedMessage.objects.filter(id=<id>, archive_transaction__type=ArchiveTransaction.LEGAL_HOLD)`
     exists after `./manage.py run_compliance_tasks` or the hold-creation rehome.
4. **Export.** `POST /api/v1/compliance/exports` with `hold_id=<id>`, then poll
   `GET /api/v1/compliance/exports/<id>` until `succeeded`.
   - Expect: the manifest shows the DM with `deleted_messages: 1`.
5. **Download.** `POST .../download_url`, then `curl -L $ZULIP<url> -o bundle.tar.gz`.
   - Expect: it downloads.
   - Expect: after 15 minutes, or after `DELETE /api/v1/compliance/exports/<id>`,
     the same URL returns 404.
6. **Import check.** `./manage.py import --destroy-rebuild-database` is *not* used.
   Run `./manage.py import review_realm <extracted dir>` instead.
   - Expect: success. Log into `review_realm` (dev login) and see cordelia's
     conversations, including the deleted DM.
7. **Token.**
   - `POST /json/compliance/tokens` (web session) gives a secret.
   - `curl -u hamlet@zulip.com:<secret> $ZULIP/api/v1/compliance/exports` gives 200.
   - `curl -u hamlet@zulip.com:<secret> $ZULIP/api/v1/messages?...` gives 401.
8. **Audit.** As `iago` (owner oversight), `GET /api/v1/compliance/audit_log?matter_id=LIT-2027-014`.
   - Expect: role granted, hold created, export created, export succeeded, link
     issued, bundle deleted, token created, each exactly once.
   - Expect: no entries from the polling in step 4.
9. **SSRF guard.** `POST /api/v1/compliance/exports` with
   `delivery={"type":"webhook","url":"https://169.254.169.254/"}`.
   - Expect: 400 "Destination address is not allowed".
10. **Release.** `POST /api/v1/compliance/holds/<id>/release`. Then use
    `time_machine` in the shell, or wait out the vacuum delay, and run
    `./manage.py archive_messages`.
    - Expect: the preserved DM is vacuumed.

## 3. Visual check of the only UI change

Use the `/visual-test` skill on Organization settings → Organization permissions:
- As an owner: the new row appears, the picker offers users only (no groups), and
  the layout is checked in light and dark themes and at a narrow width.
- As an admin who is not an owner: the row is absent.
- With `COMPLIANCE_FEATURES_ENABLED = False`: the row is absent.

## 4. Performance spot check (SC-009)

In the dev shell, run `./manage.py populate_db` extensions (or a short script) to
give one user 100,000 messages. Run an export.
- Expect: completion well under 1 hour on the dev machine.
- Expect: steady memory use, because messages are batched by
  `get_id_list_gently_from_database`.
