# Validation after implementation

Use a disposable provisioned Zulip checkout, two test realms, running PostgreSQL, RabbitMQ and workers, private temporary storage and test-only encryption keys. Configure an isolated HTTPS callback receiver and TLS MinIO with an approved endpoint and test bucket. Keep production destinations disabled. Run from the repository root.

```bash
./tools/provision
./manage.py migrate
./tools/lint zerver/actions/compliance.py zerver/views/compliance.py zerver/lib/compliance zerver/tests/test_compliance.py
./tools/test-backend zerver.tests.test_compliance
./tools/test-backend zerver.tests.test_user_groups zerver.tests.test_retention zerver.tests.test_realm_export zerver.tests.test_import_export zerver.tests.test_outgoing_http
./tools/run-dev
```

The proposed test_compliance module should supply realm fixtures, a controlled clock, temporary keys, queue draining and transport doubles. Repeat delivery against real test endpoints. Enable the proposed COMPLIANCE_EXPORT_ENABLED setting in development after verifying default denial. Use [API operations](contracts/api.md) with local test credentials. For example, after the owner grants membership, set BASE to the realm URL, AUTH to the operator email and test API key separated by a colon, and IDS to a JSON list of local custodian IDs.

```bash
curl --fail-with-body -u "$AUTH" --data-urlencode "custodian_ids=$IDS" --data-urlencode matter=LIT-2027-014 "$BASE/api/v1/compliance/holds"
curl --fail-with-body -u "$AUTH" --data-urlencode "custodian_ids=$IDS" "$BASE/api/v1/compliance/jobs"
curl --fail-with-body -u "$AUTH" "$BASE/api/v1/compliance/jobs"
```

1. Compare owner, admin and member before and after direct and nested grants. Try generic group changes as a nonowner. Verify no privilege expansion, token minting by token, ordinary API access by token or polling activity. Remove the final grant mid-transfer, regrant and verify old links and tokens stay invalid. Disable the server feature while a hold remains.
2. Seed five custodians, overlapping holds, public/private posts, an unrelated subscriber, self and group DMs, revisions, removed reactions and shared uploads. Race activation against deletion and purge. Delete an account and run retention and orphan cleanup. Check ordinary disappearance, no hold events and complete protected inventory through first release. Repeat release and verify original metadata. After final release verify normal cleanup.
3. Exercise invalid and foreign scopes, exact UTC boundaries, empty results, consent refusal and channel-only selection. Change older records during collection and restart a worker between pages. Verify stable cutoff, responsive status and bounded memory across tenfold input growth. Remove required bytes and verify failed status with no link.
4. Fetch a ready full job through its authenticated link. Extract the verified [archive](contracts/bundle.md) in isolation. On a clean matching server run `./manage.py import review /absolute/path/to/extracted-directory`. Compare IDs, participants, history, reactions, files and deletion markers to the fixture inventory. Require 100% coverage, zero unrelated messages and no reusable secrets.
5. Probe adjacent foreign and missing job numbers for every operation. Advance the clock past 15 minutes and 30 days separately. Confirm expired links fail, local bytes disappear at expiry or deletion and holds and audit remain.
6. Run weekly baseline and increment against MinIO with a late edit, deletion and missed week. Fail a transfer, restart and verify one confirmed cursor advance. Simulate callback outage, acknowledgment without fetch, interrupted fetch and successful receipt. Test redirects, changed DNS, invalid TLS, exhausted retries and deletion during upload. Verify no unapproved traffic or logged secrets.
7. Export history after deleting jobs and accounts. Reconstruct grants, holds, attempts, actual downloads, expiry and export requests from events alone. Reconcile event scope and actor against the fixture chronology.
