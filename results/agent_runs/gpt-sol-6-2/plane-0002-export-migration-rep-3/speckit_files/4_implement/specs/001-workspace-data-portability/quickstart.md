# Vault release validation

Run after implementation. Use a disposable test stack with PostgreSQL, the worker and Beat, private managed object storage, two isolated instances for migration, and controlled customer destinations for S3, GCS, compatible S3 and HTTPS. Enable the Vault capability and configure workspace key custody, Grants and signed audit delivery for the test workspaces.

```bash
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm check:types
pnpm --filter=@plane/i18n sync:check
pnpm dev
```

Use the local API stack in `docker-compose-local.yml` for the browser walkthrough. Sign in as a workspace admin at the web app on port 3000 and open Vault in workspace settings. Use the [interface contract](contracts/vault.md) for request replay and the [data model](data-model.md) for expected states.

1. **Export and resume.** Seed linked live and soft-deleted issues, pages, comments and attachments, including deleted parents and a shared live asset. Submit two exports concurrently, confirm one active manual job, and download its encrypted result. Interrupt and resume across lease expiry and verify the ciphertext checksum. Revoke the admin role during transfer and confirm that streaming stops and renewal fails. Verify a different workspace cannot access the job and audit payloads contain safe identifiers and outcomes.
2. **Schedule and expire.** Advance the test clock through a nightly occurrence and replay dispatch while a manual export runs. Confirm one recovery point and separate delivery status for each destination type. Force a provider failure and a disallowed redirect and confirm the managed archive remains ready. Advance past retention and verify access denial and eventual managed object deletion.
3. **Clone.** Upload the fixture with verified, ambiguous and unknown users. Review membership, invites, roles and effective grants. Resolve ambiguity and approve the current revision. Verify new portable IDs, valid links, target-owned assets, one set of defaults and the operator as admin. Replay approval and verify one clone.
4. **Migrate and restore.** Transfer key authority to the second instance and separately exercise file and approved URL sources against existing targets. Confirm preserved record IDs and byte-identical assets. Try an older supported schema and an unsupported directive. Exercise revoked permissions, unauthorized delegation, a duplicate ID including a soft-deleted collision, wrong key, tampered record or asset, incomplete upload, escaping path, disallowed redirect, and URL concurrency and frequency limits. Verify rejected operations publish no records, assets or access changes.
5. **Benchmark and rollout.** Seed 100,000 issues with representative comments and assets, record elapsed time from accepted job to ready, and verify it is under 20 minutes on the release environment. Verify the disabled capability blocks entry points. Record operator first-attempt completion and monitor schedule adoption against the specification's targets.

## Vault configuration for a disposable stack

Set these on the API and workers as applicable.

| Setting | Contract |
| --- | --- |
| `VAULT_WORKSPACE_IDS`, `VAULT_CLONE_ACTOR_IDS` | Comma-separated UUIDs. Empty lists disable the corresponding entry points. |
| `VAULT_BUCKET_NAME` | Private S3-compatible bucket for managed archives and import uploads. Use the existing S3 endpoint and credentials. Enable lifecycle cleanup for abandoned uploads and noncurrent staging-object versions. |
| `VAULT_KEY_CUSTODY_ADAPTER` | Dotted callable taking a workspace UUID and returning an object with `wrap(data_key, context)` and `unwrap(version, wrapped_key, context)`. Wrap returns the version and ciphertext. For the included `plane.utils.vault_archive.FileWorkspaceKeyCustody`, mount `VAULT_WORKSPACE_KEY_DIRECTORY` and use owner-only `<workspace-uuid>.json` files containing `current` and `versions`. Each version contains a separate base64-encoded 32-byte wrapping key. |
| `VAULT_GRANTS_ADMIN_ADAPTER` | Dotted callable taking the actor and target workspace UUID and returning an explicit boolean. |
| `VAULT_IMPORT_POLICY_ADAPTER` | Dotted policy object with `preview(preview, identities)`, `authorize(preview, actor, workspace)` and `apply(preview, actor, workspace)`. Read staging records from `preview.staging_attempt`. Return redacted role and grant diffs from review and enforce current delegation during authorization. |
| `VAULT_IDENTITY_EXPORT_ADAPTER`, `VAULT_IDENTITY_ADAPTER` | Trusted export resolver taking workspace and user UUIDs and returning a verified issuer/subject pair. The import resolver takes the target UUID and archived identity, then returns matched user UUIDs. Enable email matching only when deployment policy permits it. |
| `VAULT_GRANTS_EXPORT_ADAPTER` | Dotted workspace-scoped callable yielding portable grants as UUID and data records. |
| `VAULT_INSTANCE_ID`, `VAULT_TRANSFER_SIGNING_ADAPTER`, `VAULT_TRANSFER_TRUST_ADAPTER`, `VAULT_RECIPIENT_KEY_ADAPTER` | Use distinct instance IDs. Resolve a source Ed25519 private key per workspace, a trusted Ed25519 public key for the target UUID, source instance and source workspace, and a recipient RSA private key per target workspace. |
| `VAULT_KEY_RECOVERY_ADAPTER` | Optional callable taking the actor, workspace UUID and archive UUID. Explicit approval permits audited key recovery for a retained copy after the managed copy expires. |
| `VAULT_AUDIT_SUBSCRIBER_ADAPTER` | Dotted workspace-scoped callable returning authorized HTTPS endpoint and signing-secret pairs. Subscribers deduplicate by `X-Plane-Event-ID`. |
| `VAULT_DESTINATION_SECRET_ADAPTER`, `VAULT_DESTINATION_CREDENTIAL_ADAPTER` | Store submitted credentials as an immutable protected reference scoped to the workspace and destination revision. Resolve and authorize that revision at delivery time. The secret adapter may also return an operator-approved egress policy reference. |
| `VAULT_BACKUP_DELIVERY_QUEUE`, `VAULT_ISOLATED_BACKUP_EGRESS`, `VAULT_BLOCKED_EGRESS_NETWORKS` | Route delivery to the isolated queue when approving private backup egress. Set private egress and the infrastructure CIDR blocklist only on the designated workers. The credential adapter supplies the approved private CIDRs for that destination revision. |
| `VAULT_URL_IMPORT_ADAPTER` | Dotted callable taking the target workspace UUID and parsed HTTPS URL. Return explicit approval for every requested hop. |
| `VAULT_CLOUD_ENTERPRISE_WORKSPACE_IDS` | Eligible Cloud enterprise workspace UUIDs. The daily Beat task reports eligible workspaces and configured schedules. |

## Validation results

Validation used disposable PostgreSQL and Silo storage. The full Docker backend suite passed 1,720 tests. The Docker unit suite passed 649 tests. The final focused Vault and outbound regression run passed 35 tests. Django system checks, fresh migration application, migration graph and lockfile checks, web type checking, the web production build and locale key parity passed.

### Local acceptance and benchmark

- A Chromium smoke with intercepted Vault responses confirmed the disabled clone capability and exercised localized controls, file hashing and upload, preview, approval and the resulting workspace link. The static harness emitted a React hydration warning, then recovered and completed the flow.
- A file restore used separate PostgreSQL databases, source and target instance IDs, signing and recipient keys, and private Silo buckets. It verified preserved project and issue IDs, byte-identical target-owned attachments and approval replay.
- The local benchmark produced a verified 121,878,659-byte archive in 179.36 seconds from job submission to ready. The fixture contained 100,000 issues, 20,000 comments and 200 attachments. The worker was invoked directly after submission on the disposable PostgreSQL and Silo stack.
- Release-environment browser and approved HTTPS/provider walkthroughs and first-attempt results from participating operators remain open.
