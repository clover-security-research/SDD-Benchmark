# Workspace Vault validation quickstart

Use this guide on an implementation build. Run commands from the repository root. The Vault fixtures and tests described below are deliverables of that build.

## Start the validation environment

Install Docker Compose and the repository's pnpm version. Generate local environment files in a disposable checkout. The test Compose stack supplies PostgreSQL, Valkey, RabbitMQ and private MinIO storage.

```bash
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit -k vault
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/contract/app -k vault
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
