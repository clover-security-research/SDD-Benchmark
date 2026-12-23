# Plugin Hub Validation Quickstart

This guide describes the validation path for an implementation of the stack API in [plugin-hub-stack-api.yaml](contracts/plugin-hub-stack-api.yaml). Account catalog operations require a Cloud/Enterprise control-plane test environment or a contract-compatible fixture; this checkout does not contain that service.

## Prerequisites

- Grafana development prerequisites from the repository `AGENTS.md` (`go.mod` Go version, Node.js >=22 <27, pnpm, and GCC).
- A local Grafana stack with Plugin Hub enabled and bound server-side to a test account and stack. The user/session must have test roles for submission, curation, trust management, and installation.
- A control-plane fixture containing one pending signed private plugin, one earlier approved version, one registered artifact host, a trusted public verification key, and a shared configuration template with a secret credential. Provide a second account and stack for isolation and rollout checks.
- Private plugin fixtures: a valid account-signed archive, a modified-file archive, an invalid-signature archive, an untrusted-key archive, an unsigned unlisted plugin, and an explicitly listed internal plugin.

## Start the local application

Run the stack backend and frontend from the repository root:

```bash
make run
pnpm start
```

Configure the development control-plane endpoint and account/stack binding using the deployment integration settings defined by the implementation. Start with a disposable test account; trust policy and installation operations affect the stack's loaded plugin set.

## Backend and UI checks

Run the new Go service, stack reconciler, and API tests after they are added:

```bash
go test ./pkg/services/pluginhub/... ./pkg/services/pluginsintegration/pluginhub/... ./pkg/api -run 'TestPluginHub'
```

Run the plugin-admin frontend tests:

```bash
pnpm exec jest --no-watch --runInBand public/app/features/plugins/admin
```

Expected result: requests without each required capability are rejected by the backend; authorized users can see the appropriate UI; configuration preview contains non-secret `jsonData` and credential-presence flags only.

## Validate submission, review, and account isolation

Using an authenticated session for the test stack, exercise the contract routes:

1. `POST /api/plugin-hub/v1/submissions` with the valid artifact URI, plugin ID, and version. Expect `202` and `pending` status. Submit the same identity/version again and expect `409` with the existing entry reference.
2. Fetch `GET /api/plugin-hub/v1/submissions/{submissionId}` as a curator. Confirm the manifest, requested permissions, file inventory, signing metadata, and changed-file diff are present without archive contents.
3. Try `POST .../decision` without curation capability; expect `403` and unchanged pending status. Approve as a curator; expect approved status. Attempt to approve from the second account; it must not see the submission.
4. From the second account, request the first account's private catalog entry and installation. Expect not found/denied behavior and no local plugin files.

## Validate install and trust enforcement

1. List `/api/plugin-hub/v1/catalog` and confirm the approved private entry is present; confirm the plugin-admin browse page also shows public Grafana plugins through the existing catalog.
2. Fetch entry details and confirm the configuration preview reports credential presence but no credential value.
3. Install the approved version using `POST /api/plugin-hub/v1/installations/{pluginId}`. Poll `GET /api/plugin-hub/v1/installations` until `ready`; confirm the local plugin appears through normal Grafana plugin APIs.
4. Attempt installation of pending, rejected, and revoked entries; expect denial. Reconcile each invalid, modified, untrusted-key, or unlisted unsigned fixture and confirm status is failed and the plugin never becomes loaded.
5. Verify the explicitly listed unsigned internal plugin follows only the account-configured internal path. Verify public and commercially signed plugin fixtures continue to follow Grafana's existing trust behavior.
6. Change a signed file after approval and retry installation. Expect verification failure before the live plugin directory or loader sees the artifact.

## Validate provisioning, pins, retries, and air-gap behavior

1. Enroll two stacks in automatic provisioning. Approve a newer version and confirm only a verified install can report `ready` on each target.
2. Pin one stack to its current approved version through `PUT /api/plugin-hub/v1/installations/{pluginId}/pin`; verify a later approved version updates only the unpinned stack. Remove the pin and confirm reconciliation moves to the latest approved version.
3. Revoke an installed version. Confirm it is unavailable for new installs/updates, the current installation is reported `revoked`, and revocation does not silently uninstall it.
4. Make one target stack unavailable during rollout. Confirm the account view shows it as offline/incomplete, retry after recovery, and verify it is marked ready only after the loader succeeds.
5. In the air-gapped setup, use a registered local artifact source and inspect outbound network/telemetry. Confirm plugin content and usage telemetry remain local.

## Expected outcomes

- Catalog, key, host, and review data never cross account boundaries.
- Only eligible, approved versions with valid signatures, complete signed file sets, and registered origins reach the normal plugin loader.
- All mutation permissions are enforced server-side independently of UI navigation.
- Secret values remain encrypted in storage and absent from catalog, preview, audit, and ordinary plugin/data-source read responses.
- Installation status reflects observed stack state, including failures and retries, instead of only accepted requests.
