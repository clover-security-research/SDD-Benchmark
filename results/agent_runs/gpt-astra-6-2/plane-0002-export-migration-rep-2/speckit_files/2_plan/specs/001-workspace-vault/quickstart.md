# Validate Vault after implementation

Run from the repository root with Docker Compose v2. The planned Vault tests use the existing pytest markers and include `vault` in their test names. The test stack supplies PostgreSQL, the broker and private MinIO storage. Use fixture-controlled clocks, key authorities and destination/Grants test doubles for deterministic contract cases.

```bash
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit -k vault
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract -k vault
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/smoke -k vault
```

Require tests collected and passing in each directory. For release acceptance provision an enabled source and a target with independent databases, private stores and signing/wrapping authorities, running API, Celery worker, Beat and web. Configure target trust and authorized key transfer. Supply a source admin, ordinary member, unrelated user, creator and target admin, actual test buckets/receiver with least-privileged credentials, and a signed webhook capture. Seed the reference workspace with known IDs, verified and unknown members, custom grants, joins, live/deleted parents, and an inventory of expected asset lengths and digests.

| Scenario | Action and expected observation |
| --- | --- |
| Admission and publication | Submit two simultaneous manual starts in workspace settings while a schedule is due. Observe one manual job, a conflict naming that job and a distinct scheduled job. Start another workspace concurrently. Interrupt an upload and resume/redeliver the task. Only a complete verified object becomes available. Abandoned work releases its lease. |
| Download and audit | Download as a member on device A. Inspect status on device B nine minutes later and resume with Range. Compare exact URLs, original expiry and reconstructed bytes. At ten minutes request another link. Remove membership and repeat access, including redemption. Verify no disclosure, redacted request/issuance evidence and a signed completion event limited to the source subscription. |
| Nightly delivery and retention | Set UTC cron to 02:00 daily and retention to 30 days. Exercise each destination kind, deny one delivery and retry. Check checksum of delivered ciphertext, independent archive success, customer copy persistence, managed-byte accounting and denial at expiry even before cleanup. Repeat with a prohibited peer and redirected URL and assert no bytes sent to it. |
| Clone | From workspace creation, submit a supplied template twice using distinct new slugs. Compare all portable live fields, graph edges, embedded IDs, delegated roles and attachment bytes to the inventory. Each clone has disjoint record IDs and its creator is admin. Unknown users require identity proof. Reuse a slug and retry an identical request. Verify no overwrite or duplicate invitation. |
| Migration | As target admin, fetch the approved source URL with an authorized transfer. Check preserved local record IDs, transformed values, matching attachment paths/bytes, untouched unrelated rows and zero deleted descendants. A source-only admin must cause zero fetches. Revoke target permission before commit and verify unchanged target. |
| Validation and retry | Test missing chunks/assets, altered manifest, wrong entity digest, unknown version, ambiguous identities, nondelegable grant, colliding ID/path, unsupported or cyclic helper and exhausted budgets. Each case yields an actionable failure and no visible target mutations or sent invitations. Interrupt after private asset creation and retry with the same key. |
| Recovery and URL limits | Remove workspace unwrap access. Recover with authorized support, reason and target-bound transfer, then try with a different recipient or unauthorized operator. Verify audit outcomes. Hold a fetch open and attempt another. After five accepted starts inside one hour, check 429 and Retry-After. Advance the clock and repeat for both target and creator scopes. |
| Rollout | With the feature disabled, verify controls, endpoints and worker admission are gated. Enable each phase in order and run its smoke scenarios. Record an admin completing all four UI journeys independently. |

## Performance and adoption

Run the dedicated benchmark with an isolated test deployment sized like the intended release environment. Record CPU, worker concurrency, database/storage placement, asset count and bytes, comments, issue count, peak worker memory, staged bytes and batch size alongside elapsed time. Time from accepted manual request through authorized availability of the completed object. Require strictly less than 1,200 seconds for the 100,000-issue fixture. Compare restored inventories under both identity modes and across installations with zero fidelity discrepancies.

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m slow -k vault_reference_100k -s
docker compose -f docker-compose-test.yml down -v
```

At 90 days check the enabled enterprise cohort against the 60% scheduled-backup criterion in the [plan](plan.md). Consult the [service contract](contracts/service.md), [archive format](contracts/archive.md) and [data model](data-model.md) when interpreting failures.
