# Validation guide

Run after implementation in a disposable provisioned Zulip checkout with PostgreSQL, RabbitMQ and private test storage. Use synthetic data only. The compliance test modules below are planned fixtures. They should override enablement, wrapping keys, clock and routing locally, drain queued events deterministically and use two independent database connections for race tests.

```bash
./tools/provision
./manage.py migrate
./tools/test-backend zerver.tests.test_compliance_access zerver.tests.test_compliance_audit
./tools/test-backend zerver.tests.test_compliance_holds zerver.tests.test_retention
./tools/test-backend zerver.tests.test_compliance_export zerver.tests.test_import_export zerver.tests.test_realm_export
./tools/test-backend zerver.tests.test_compliance_delivery zerver.tests.test_outgoing_http
./tools/lint zerver zproject api_docs
```

For an API smoke test start ./tools/run-dev and the high-latency worker in the development environment. Enable the proposed COMPLIANCE_ENABLED setting with test keys. Set BASE to the development realm URL ending in /api/v1/compliance, OWNER_AUTH and OPERATOR_AUTH to separate email:API-key pairs, VERA to the operator ID and CUSTODIANS to a JSON array of five local user IDs.

```bash
curl -u "$OPERATOR_AUTH" "$BASE/jobs"
curl -u "$OWNER_AUTH" -d "user_id=$VERA" "$BASE/operators"
curl -u "$OPERATOR_AUTH" -d matter=LIT-2027-014 --data-urlencode "custodian_ids=$CUSTODIANS" "$BASE/holds"
curl -u "$OPERATOR_AUTH" -d matter=LIT-2027-014 --data-urlencode "custodian_ids=$CUSTODIANS" "$BASE/jobs"
curl -u "$OPERATOR_AUTH" "$BASE/jobs"
```

Expect denial, grant, effective hold, sequential job ID and eventual ready state. Use [API operations](contracts/api.md) for the following checks.

1. Compare owner, admin, member and operator in both realms. Exercise mixed IDs, subgroup changes, token delegation, ordinary API calls and revocation during queued work. Expect no unauthorized data or extra admin rights. Disable the feature and verify preservation continues.
2. Seed overlapping holds, private and public channels, both DM types, shared files and unrelated controls. Race activation against purge. Edit, remove reactions, delete individually and in bulk, delete the account and run retention. Verify originals, versions and attribution survive one release. Repeat release and check unchanged time. After final release verify ordinary expiry and no custodian notices.
3. Export nonconsenting users across multiple shards. Mutate after staging starts. Check exact source IDs at both date boundaries, deduplication, channel-only scope and zero matches. Download through a manual link and run the isolated review import fixture against [the bundle contract](contracts/bundle.md). Require exact reconciliation and disabled access. Remove a required file and corrupt a shard in separate trials. Expect blocked delivery and rejected import respectively.
4. Issue an unused link, interrupt a stream, complete another, delete the job and advance past expiry on a second job. Verify links fail. Export matter history after account removal and reconstruct actors, periods, attempts and outcomes without secrets or false downloads.
5. Run the delivery fixture with a TLS callback receiver and disposable MinIO behind the approved test proxy. Exercise unapproved routes, redirects and invalid certificates. Advance two weekly intervals with a timeout, duplicate queue event, old-message edit and removal. Verify stable delivery ID, increasing delays, unchanged cursor until actual receipt, exact delta replay and local cleanup. Repeat with suspension, cancellation, credential revocation and expiry during retry. Confirm no later transfer.
