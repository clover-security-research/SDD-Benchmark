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
