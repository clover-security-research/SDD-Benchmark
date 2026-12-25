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

### Deployment settings

Set the same Vault configuration on the API and workers. Configure `FEATURE_VAULT=1`, a comma-separated list of eligible workspace UUIDs in `VAULT_ENTITLED_WORKSPACES`, and the last approved phase in `VAULT_RELEASE_PHASE`. Phases in order are `archive`, `download`, `schedule`, `transforms`, `restore` and `transfer`. Explicit creator UUIDs in the entitlement list enable clone intake before a target exists. The default `VAULT_ROLLOUT_STAGE=design_partners` admits explicit IDs only. After approval, promote to `self_managed_1_11` to permit wildcard entitlement on self-managed installations, then `cloud_ga` to permit it on Cloud as well. Explicit entitlement continues to admit pilot workspaces at each stage.

Use a stable UUID for `VAULT_INSTALLATION_ID`. Supply `VAULT_WORKSPACE_KMS_KEYS` as a JSON mapping from workspace UUID to KMS key ARN and `VAULT_RECOVERY_KMS_KEY` as the independent recovery ARN. Supply the raw 32-byte Ed25519 signing key as base64 in `VAULT_SIGNING_KEY`. Configure `VAULT_TRUSTED_SIGNERS` as a JSON mapping from installation UUID to base64 raw public key, including the local installation. Self-managed installations can use `VAULT_WRAPPING_PROVIDER=static` with explicit recipient IDs and `VAULT_STATIC_WRAPPING_KEYS`, a protected JSON mapping from each ID to its independently provisioned base64 32-byte key. Use KMS recipients for cross-installation key transfer.

Set `VAULT_GRANTS_AUTHORITY` to the deployment's Django-importable authority class. Its `permits(actor, workspace, operation)` method checks creation, administration, delegation and key-access grants. During restore and invitation acceptance, `lock_authority(actor, workspace)` locks the relevant authorization state until transaction completion and returns its revision. Custom roles use `export_workspace_roles`, `can_delegate_role` and transaction-bound `assign_role`. An issuer-aware identity authority can supply `export_identity(user_id)` and `resolve(issuer, subject)` through `VAULT_IDENTITY_AUTHORITY`.

For recovery, map exact authenticated IAM principal ARNs to operator UUIDs in `VAULT_RECOVERY_OPERATORS`. Configure approved installation UUIDs in `VAULT_TRANSFER_RECIPIENTS` with a destination KMS key ARN (`key`) and a private S3 inbox (`bucket`). Grant the source service write access and the designated receiver read access. Configure that receiver's `VAULT_TRANSFER_INBOX` and `VAULT_TRANSFER_KMS_KEY`. The recovery command accepts the archive UUID, `--reason`, `--recipient` installation UUID and `--target` workspace UUID. It resolves the operator from STS and checks an archive-workspace recovery grant and a recipient/target-specific transfer grant.

Bucket delivery uses HTTPS and public peers by default. On self-managed installations, `VAULT_PRIVATE_BUCKET_PEERS` can contain explicit JSON pairs of bucket hostname and private IP. This setting applies only to bucket uploads. Keep storage buckets private and enable object versioning for version-specific orphan cleanup.

### Working-tree validation on 2026-12-25

The reference export reached an authenticated download in 64.06 seconds against the 1,200-second threshold. The fixture contained 100,000 live issues, 10,001 live comments and 65 live attachments totaling 16,777,472 bytes. One inline Celery task ran in the API test image with 500-row snapshot batches, PostgreSQL and private MinIO in the isolated Compose network. The x86-64 container saw 192 logical CPUs and no cgroup CPU quota. The run staged 95,111,872 payload bytes, published 96,110,836 encrypted bytes and reached 252,680 KiB peak process RSS.

The automated journeys exercised worker termination during multipart export, two-device download, and an interrupted clone after private asset creation. The custom S3 destination sent a signed HTTPS request through a TLS endpoint to a private MinIO bucket. MinIO validated the signature, and the retrieved customer copy matched the encrypted source byte for byte. The managed S3, GCS and generic HTTPS adapters used test receivers.

Cross-installation migration used separate PostgreSQL databases, private buckets and installation identities. The target accepted both supplied-file intake and URL intake through a controlled source receiver. The recovery test used Moto KMS, with a test implementation of its missing ReEncrypt operation. The rollout tests exercise explicit design partners, self-managed expansion, Cloud expansion and paused phases. Keep ingress access logs configured to redact Vault query strings on deployments with additional proxies.

Release acceptance remains open for operator-provisioned managed destinations and an independent administrator completing the four web journeys without assistance. No production rollout or customer adoption measurement was performed.

Both fidelity comparisons passed for the seeded project, issue, comment, page, project-page relation, file asset and their referenced portable records. The tests compared every registered field after applying the expected target workspace, record and verified-user ID mappings. They also checked attachment bytes, disjoint clone IDs, preserved migration IDs and the unrelated target project.

A second 100,000-issue run reached authorized download in 66.49 seconds, with 95,111,874 staged bytes and 304,172 KiB peak process RSS in a process that had already run the other release tests. The final non-benchmark Vault suite passed 66 tests. The focused archive and reader run also passed after adding two Windows drive-path rejection cases.
