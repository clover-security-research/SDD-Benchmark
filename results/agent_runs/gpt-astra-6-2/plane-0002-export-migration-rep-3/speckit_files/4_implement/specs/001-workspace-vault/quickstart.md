# Validate Workspace Vault

Run this guide against the implemented feature. The selectors below run the Vault fixtures and acceptance tests. Use synthetic workspaces, private test buckets and test key services.

## Start the test environment

From the repository root with Docker Compose v2 installed, initialize the environment and run the API checks. The test stack provisions PostgreSQL, Valkey, RabbitMQ and S3-compatible storage.

```bash
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit -k vault
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/contract -k vault
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/smoke -k vault
```

Require a positive collected count for every selector. Run web and locale checks with the repository’s pinned pnpm.

```bash
pnpm check
pnpm --filter=@plane/i18n sync:check
```

For acceptance, configure the full Vault stage and test trust providers on separate source and target instances. Enable workers and the UTC scheduler. Seed a source admin, active member, outsider, authorized creator, target admin, verified match, invited identity and custom role. Include live and deleted issues, comments, pages, rich-text links and attachments with known byte digests. Freeze the test clock for time-dependent checks. Use the [API contract](contracts/api.md) for routes and the [archive contract](contracts/archive.md) for fixture construction.

## Acceptance runs

| Journey | Exercise | Pass condition |
| --- | --- | --- |
| Manual export | Submit two concurrent admin requests. Leave and reopen history as an active member. Interrupt one worker after a chunk and exercise the lease/retry path. | One active manual job. No partial download. A failed or abandoned job releases the slot. Successful inventory matches expected live rows, links, roles and asset bytes, including exclusions below deleted parents. |
| Download and audit | Request status and download from two devices. Resume with an HTTP Range request. Advance ten minutes, reissue, then advance past retention. Try both routes as an outsider and a removed member. | Same read-only URL during its lifetime, partial content resumes at the requested offset, expired URL fails and fresh issuance is audited. Expiry blocks access even while cleanup retries. Unauthorized callers learn no job details. Verify audit count, masked query values and one logical owning-workspace completion event across retries. |
| Nightly backup | Configure a 30-day UTC schedule. Trigger twice for one occurrence alongside a manual run. Test each destination type, a receiver outage and retry, then disable or omit the destination. | One scheduled archive plus the separate manual job. Hosted completion survives delivery failure. Retry uses the same logical delivery. Expiry removes hosted bytes, history persists and the customer copy survives. |
| Clone | Supply one archive twice with distinct target names, then repeat using an occupied name. Compare records, embedded references, permissions and attachment hashes across the clones. | Disjoint workspace-owned IDs, creator admin in each clone, links resolve locally. Name conflict leaves the occupied workspace intact. |
| Cross-instance migrate | Upload an older signed fixture and repeat against a clean target via HTTPS. Exercise approved recovery with an operator and reason. Revoke target rights between preflight and commit on a separate run. | Preserved IDs, transformed values, scoped roles and correct asset bytes. Only verified matches activate immediately. Acceptance activates each unmatched invitation once. Recovery history identifies archive, workspace, operator and reason. Revocation leaves no visible rows or side effects. |
| Validation failures | Use fixtures with a missing asset, mismatched entity digest, untrusted source, unsupported version, invalid helper, ambiguous identity, collision or unassignable grant. Retry a failed job. | Actionable failure identifies the affected item. Compare target inventory, invitations, grants and existing data before/after. No partial changes or duplicate notifications. |
| Transfer controls | Use controlled transport doubles for changed addresses, blocked hops, cross-origin credentials and the scoped on-premises exception. Submit overlapping fetches and six starts inside a rolling hour. | Policy denies a blocked connection before any archive bytes or credentials are sent. Excess fetches return retry timing. Source-only admin cannot initiate a target fetch. |
| Rollout | Disable the flag and enable each stage in order. Try both web actions and direct requests, including queued work. | Only released capabilities execute. Existing expiry cleanup continues. Missing trust, identity or authorization dependencies produce a closed capability gate. |

## Release workload and adoption

Seed 100,000 eligible issues on a deployment matching the release worker, database and storage configuration. Include representative links, comments and attachments. Record fixture cardinalities and byte sizes, instance sizes, queue contention and worker concurrency with each result. Time from the accepted request to the first successful authorized download redirect. Require under 1,200 seconds and verify the finished inventory. During the 90 days following availability, measure enabled schedules against the eligible enterprise workspace population and compare with the 60% target.

After isolated validation, remove the test stack and its disposable volumes.

```bash
docker compose -f docker-compose-test.yml down -v
```

## Deployment configuration

Set a stable UUID in `VAULT_INSTANCE_ID` on the API, workers and scheduler. Set `FEATURE_VAULT=1` and choose a cumulative `VAULT_STAGE` from 1 through 6. Stage zero disables the feature. Supply the dotted path of a deployment-owned callable in `VAULT_INTEGRATION_FACTORY`. It returns the same adapter configuration to each process.

| Stage | Additional integration |
| --- | --- |
| 1 | `keys` wraps workspace and recovery keys and signs each archive. `ManagedKeys` accepts an AWS KMS client, workspace key map, recovery key, signing key and trusted source signers. `storage` reads immutable object versions and provides private upload, expiry, cleanup and presigning. `VaultStorage` uses the configured Plane S3 bucket. |
| 2 | `audit` seals and opens confidential link and credential bytes through its `encrypt` and `decrypt` methods. Use a persistent deployment-managed secret shared by the API and workers. |
| 3 | Enable `delivery` after provisioning outbound access for the configured providers. Self-managed deployments can set `VAULT_PRIVATE_STORAGE` in trusted Django settings, keyed by exact hostname and port with approved network ranges. |
| 4 | Enable `trust` after installing the source signing-key trust mapping. |
| 5 | `identities` supplies portable identity evidence and resolves verified issuer/subject pairs. `grants` exports role definitions and assignments, checks settings and assignment authority, prepares target-scoped changes, publishes them in the activation transaction and activates pending grants at invitation acceptance. |
| 6 | `recovery` authorizes and audits scoped key transfers between authenticated services and unwraps a previously transferred archive key for its authorized target. |

Administrators can subscribe an existing workspace webhook by setting `export_completed` to `true` through the workspace webhook PATCH endpoint. Each dispatch uses the existing webhook signing secret.

Run `pnpm --filter web test` after building the web application's workspace dependencies. To repeat the storage-backed workload, set `VAULT_CAPACITY_S3=1` and configure a disposable private S3-compatible bucket through the normal API storage settings. The test seeds source assets and removes its own objects.

## Local acceptance evidence

The PostgreSQL 15.7 capacity run used one in-process worker, an S3-compatible container and a private bucket. The shared host exposed 192 logical CPUs and 743 GiB of RAM. The test database used tmpfs. There was no broker queue wait. The fixture included 100,000 eligible issues, a project, a comment, an issue link and a 21-byte immutable attachment, alongside soft-deleted content. The test verified the entity digest, issue count, authorized redirect, repeat link issuance and a 25-byte HTTP range against the actual ciphertext.

The four destination protocols used controlled receivers for success, outage and retry. Clone and migration exercised synthetic source and target identities, including a previously supported archive schema. Production KMS, customer networks, enterprise adoption and release-environment capacity require deployment-specific evidence. Release order remains enterprise design partners, self-managed 1.11, then Cloud general availability.

The final run produced **1,110,574 encrypted bytes** and reached the first authorized redirect in **7.95 seconds**, within the 1,200-second acceptance limit. All 63 distinct backend Vault cases and the web history test passed. Repository checks passed all 56 tasks. The production web build, locale synchronization, Django migration drift check and both Caddy configuration adaptations passed.
