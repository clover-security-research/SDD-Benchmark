# Validate Plugin Hub after implementation

## Environment

Use the toolchains pinned in go.mod, .nvmrc and package.json. Provide an entitled Enterprise or Cloud test account A with two independent stack runtimes, a second account B, an account admin, submit-only author, curator, member and an installer scoped to one stack. Give the second stack its own installer. Each stack needs a trusted binding to its account authority, its own data directory and database, a configured canonical URL, a reachable Secrets Manager and a test data-source endpoint. Register a private artifact host. Configure a test signing handle with both stack origins and use synthetic credentials. Enable pluginHub on the test deployments and enable the account in admin settings.

From the repository root, install dependencies and run the backend and frontend in separate shells for a local test stack. Use the same build for both independent stacks.

```bash
pnpm install --frozen-lockfile
make run
```

```bash
pnpm start
```

After the feature packages exist, run the focused suites. Exercise SQL-backed cases against each supported database in the repository's integration matrix.

```bash
go test ./pkg/services/pluginhub/... ./pkg/plugins/manager/signature/...
pnpm exec jest --no-watch --runInBand public/app/features/plugins/admin
```

## Acceptance run

Use the [API contract](contracts/hub.md) for operation names and the [data model](data-model.md) for expected states. Prepare signed data-source releases 1.0.0, 1.1.0 and 2.0.0, a template that can query the fixture endpoint and a public catalog fixture with the same plugin ID.

1. Check disabled and unentitled accounts first. Hub access must be denied and an existing instance-local plugin must still load. Enable A. Submit private 1.0.0 with the template. Confirm the member sees the signer, separate publisher rows and configured-secret indicators. As B, request the exact A release and template; expect 404. As submitter, attempt approval; expect 403. As installer, attempt install before approval; verify the slot stays empty.
2. Enroll stack one for the private publisher. Review the first-release indicator, manifest, files and permissions and approve the exact revision. Check the approval actor and one automatic target. Stack two stays unchanged. As its installer, preview the defaults and install once. Run a dashboard query using the provisioned data source. Check response bodies, data-source detail, logs, audit and metrics for the synthetic credential; it must be absent. Check the stack-scoped audit and stable data-source UID.
3. Pin stack one to 1.0.0. Submit 1.1.0 with a changed file, permission and template. Inspect the diff against 1.0.0. Approve 1.1.0 and run reconciliation. Only stack two advances. The installer for stack two cannot change stack one's pin. Unpin as stack one's installer and verify convergence. Approve 2.0.0; only explicit install advances to the new major. All steps retain the selected source.
4. Repeat a request concurrently, disconnect a worker during staging and restart it after lease expiry. Check one managed data source, one active release and per-stack outcomes. Lower the account limit to one, request two deployments and confirm the second waits while the first holds its lease. Check another account can progress independently.
5. Use fixtures with a mismatched root, untrusted signer, inconsistent file or external asset checksum, outside-directory archive member and an unregistered redirect destination. Each must fail before activation; the redirect receiver must observe zero connections. Confirm the previous release still serves a dashboard query. Change template or archive after review and verify the old approval cannot activate the change.
6. Rotate the private key, list old-key dependents and verify both trusted keys during overlap. Revoke the old key and check affected versions. Revoke a pinned or queued release, restart a worker and reload the stack. No new backend process, frontend module or asset from that revision may become available. Verify public trust refresh independently using the connected test key source.
7. Repeat submission, review and install in a local-only deployment using locally imported public keys, a private signer and registered local storage; deny external egress and inspect attempted connections. Verify successful local operations with zero external key, artifact or telemetry requests.
8. Inspect usage dashboards and account/stack audit history for each transition. Leave one rollout outstanding and one failed. Verify those states remain visible alongside completed latency, pin coverage and eligible-update lag. Use a seeded 90-day cohort to check adoption and unsigned-setting calculations. Record preview evidence and AppSec review status for the GA decision.
