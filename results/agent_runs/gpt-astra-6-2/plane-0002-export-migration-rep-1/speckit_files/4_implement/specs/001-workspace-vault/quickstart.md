# Workspace Vault validation quickstart

Use this guide on an implementation build. Run commands from the repository root. The Vault fixtures and tests described below are deliverables of that build.

## Start the validation environment

Install Docker Compose and the repository's pnpm version. Generate local environment files in a disposable checkout. The test Compose stack supplies PostgreSQL, Valkey, RabbitMQ and private MinIO storage.

```bash
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit -k vault
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/contract -k vault
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/smoke -k vault
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Require collected and passing tests in each selection. Use the development Compose API/worker/beat stack and `pnpm dev` for interactive validation. Start the interactive services in separate terminals.

```bash
docker compose -f docker-compose-local.yml up --build
```

```bash
pnpm install --frozen-lockfile
pnpm dev
```

Enable the corresponding cohort on each participating instance. Provision private archive storage with expiry enforcement, a test signing identity, workspace and recovery wrapping providers, Grants decisions, verified test identities and an audit webhook collector. For integration runs provide sandbox S3, GCS, custom bucket and HTTPS destinations on publicly reachable TLS endpoints. Keep the test stack's internal MinIO endpoint for trusted Plane storage.

## Exercise the four journeys

1. **Manual export and download.** Seed two workspaces, an admin, a guest, a former member, and a nonmember. Include linked issues, page content, custom grants, comments, attachment bytes, a deleted ancestor and a live child of that ancestor. Keep an independent expected inventory. Submit two manual requests concurrently. Check one queued job and one conflict identifying it. Close the page, return as the guest on two sessions, request the archive twice and compare links. Resume a transfer with HTTP Range and compare the reassembled bytes. Advance the test clock beyond ten minutes and check that the link changes. Confirm outsiders receive no metadata and membership removal prevents new requests. Verify activity masking and the completion webhook object key. Interrupt a worker before its last chunk and verify that no partial object is published and a new manual run can start after failure.
2. **Nightly backup.** Set a UTC nightly schedule with the default 30-day retention. Run the dispatcher twice for the same instant during a manual run and verify one independent scheduled archive. Repeat with each supported destination and compare delivered bytes. Make a receiver unavailable and retry delivery. Verify the Plane backup remains downloadable and delivery reports its own failure. At the retention boundary check the status, fresh downloads and a previously issued URL. Confirm Plane removes its copy while the customer copy survives. Disable the schedule and advance past its next tick.
3. **Template clone.** From an account with workspace creation rights, upload the fixture and request a fresh name. Compare all live rows and asset digests with the inventory through the clone ID map, including links embedded in documents. Edit a cloned issue, then check the source value. Confirm the caller is admin. Repeat with an occupied name, and with a request from an account lacking creation rights. Neither attempt may modify an existing workspace.
4. **Migration.** Configure trust and authorized source key access on a second instance. Restore by upload to one empty target and by customer URL to another in a separate database so preserved IDs do not collide. Verify original domain IDs, all relationships, byte digests, verified matches, invitations and effective grants. Repeat with a source-only admin, revoked target authorization during staging, and missing source key authority. Check that unauthorized submission performs no retrieval and failed publication leaves the original target intact.

## Validate failure boundaries and release gates

- Exercise a signed fixture for each declared transform and helper. Test malformed directives, cycles, undeclared fields and the 100-operation boundary. Test an unsupported version, altered signed manifest, mismatched entity or asset bytes, duplicate paths, foreign references, conflicting IDs, ambiguous identities and nondelegable grants. Check zero visible imported rows, files, invitations or notifications on failure. Repeat successful and interrupted jobs to verify idempotency.
- Use controlled resolver and transport fixtures to check every redirect and reconnect. Verify disallowed addresses receive zero requests and foreign origins receive zero credentials. Submit concurrent URL jobs and six starts in a rolling hour. Assert the applicable target or operator limit and retry time. Exercise approved and denied recovery and inspect the redacted actor, authorization, source and outcome history.
- Run the 100,000-issue fixture on a representative worker and storage deployment with real queues. Record fixture asset bytes, deployment size, worker concurrency and elapsed time from submission through publication. Require less than 1,200 seconds and zero inventory discrepancies. A test-mode eager worker cannot establish this timing.
- Have release operators finish all four journeys unaided. Require zero fidelity discrepancies after applying only documented transforms and ID mappings. Record the eligible cohort baseline, then measure enabled schedules at day 90 against 60%.

See [the data model](data-model.md) and [interface contracts](contracts/) for observable fields and state. Tear down the disposable test stack after validation.

```bash
docker compose -f docker-compose-test.yml down -v
```

## Implementation validation run

On 2026-12-24 the 100,000-issue run used one Django submission process, one Celery solo worker (concurrency 1), RabbitMQ, PostgreSQL 15 and a private S3-compatible MinIO service on the same Linux x86-64 host. The fixture contained one 1,048,576-byte attachment. The benchmark used test wrapping/signing credentials and the actual broker and object-storage clients.

| Measurement | Observed |
| --- | ---: |
| Submission through observed downloadable publication | 32.32 s |
| Admission timestamp to worker claim | 1.66 s |
| Snapshot, live closure and attachment read | 20.63 s |
| Ordered chunk generation | 3.46 s |
| Chunk reconciliation, gzip, tar and Tink streaming encryption | 2.78 s |
| Remaining worker time including upload, verification and publication | 2.08 s |
| Worker peak RSS | 196,528 KiB |
| Peak private staging bytes sampled every 50 ms | 192,932,572 |
| Published object | 4,072,745 bytes |
| Reconciled issue records | 100,000 |
| Authorized download response | HTTP 302 |

The 1,200-second gate passed on this deployment. Partner infrastructure and public cloud provider acceptance require their own measurements.

### Deployment configuration

Set the deployment UUID in `VAULT_INSTANCE_ID`. Mount a protected trust registry at `VAULT_TRUST_FILE` on the API and workers. The built-in KMS provider reads these fields:

| Registry path | Value |
| --- | --- |
| `signing.id`, `signing.private_key_path` | Local signing key ID and mounted Ed25519 private PEM path |
| `instances.<instance>.signers.<id>` | Base64 raw public key for an explicitly trusted source signer |
| `instances.<instance>.workspaces.<workspace>.current_version` | Active workspace key version |
| `versions.<version>` within that workspace | Workspace and recovery AWS KMS key ARNs under `workspace` and `recovery`, and `encrypted_keyset` containing the base64 Tink encrypted binary streaming keyset. Provision the keyset using the workspace KMS AEAD and canonical JSON array `[instance,workspace,version]` as associated data. Retain previous versions for existing archives. |
| `unwrap_grants` within that workspace | Source-authorized entries with `actor`, `archives`, `valid_from` and `valid_until` |
| `recovery_approvals` within that workspace | Evidence-reference map recording archive, actor, approver, scope and validity matching the recovery grant |
| `link_key`, `destination_key`, `secret_region` | KMS ARNs for ephemeral links and destination credentials, and the Secrets Manager region |

Configure `VAULT_EXPORT_GRANTS`, `VAULT_GRANTS_PROVIDER` and `VAULT_APPLY_GRANT` with the deployment's permission adapters. These enumerate source grants, check target delegation and write approved grants in the publication transaction. For destination credentials, HTTPS accepts an `authorization` value, S3 accepts `access_key`, `secret_key` and optional `session_token`, and GCS accepts the service account JSON object.

Mount `VAULT_ROLLOUT_FILE` with cohort entries keyed by `enterprise_partner`, `self_managed_1_11` or `cloud`. Each entry lists enrolled workspace IDs in `workspaces`, approved global clone operators in `clone_operators`, a `through` stage and a `validated` map. Set `paused` to false after validating the stages in sequence. Record the UTC `launched_at` and distinct `eligible_enterprise_workspaces` at launch for the day-90 measurement.

### Journey results

Automated Chromium sessions exercised the existing issue-export dialog, a UTC schedule saved across reload and then disabled, manual export and archive download after navigation, and named clone upload through completion. A migration of an archive from the same live workspace reported an ID conflict. A second deployment with its own database and instance ID produced an archive for the browser to upload into the selected target. The job completed and a database query confirmed the expected issue in that target.

The backend journeys compared preserved or remapped IDs, document references, joins, membership roles, custom grant bindings, invitations and attachment bytes using an independent expected fixture. Private MinIO stored the archives. The customer delivery and remote URL tests used controlled receivers. The implementation run used browser automation for the operator journeys because release operators and customer cloud credentials were unavailable. Production rollout still requires the live provider and human acceptance runs above.
