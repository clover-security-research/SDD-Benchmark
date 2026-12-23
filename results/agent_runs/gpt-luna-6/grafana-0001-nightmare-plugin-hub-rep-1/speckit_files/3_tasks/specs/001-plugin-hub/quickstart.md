# Plugin Hub Quickstart Validation

This guide validates the end-to-end workflows after implementation. See [data-model.md](data-model.md) for ownership/state and [contracts/plugin-hub-api.md](contracts/plugin-hub-api.md) for HTTP and error semantics.

## Prerequisites

- A development Grafana build with an Enterprise/Cloud test entitlement and the Plugin Hub capability enabled.
- A test account with two stacks: one opted into account-wide provisioning and one not opted in. Each stack has trusted account and stack context from the platform integration.
- Users assigned separately to Hub submit, curate, install, and account-admin permissions, plus a user without those permissions.
- A valid privately signed plugin archive with an additional checksummed asset, a second valid version, an invalid/modified archive, an untrusted-key archive, a Grafana-signed public plugin, and a designated and non-designated internal plugin ID.
- One registered artifact host and one unregistered host, plus a template containing both public values and a secret field.

## Start a Development Environment

Start backend and frontend using the repository's normal workflow:

```bash
make run
```

In another terminal, serve the frontend if the development setup requires it:

```bash
pnpm start
```

Configure the account control-plane test endpoint and credentials using the platform's development configuration. Do not put service credentials in browser settings. Apply any stack-local database migration through the standard Grafana startup/migration path.

## Validate Submission, Review, and Isolation

1. Sign in as a submitter and upload the valid private archive from the plugin management Hub workflow.
2. Sign in as a curator and inspect the pending version's manifest summary, complete file list, declared permissions, signature/key identity, and diff from the previous approved version.
3. Approve the version and verify that the account audit record contains the curator, plugin ID/version, decision, and time.
4. Attempt submission and review as the unauthorized user; expect a permission error and no catalog state change.
5. From a second account, request the first account's entry, submission, key, and template; expect account-isolated not-found/denied responses without metadata disclosure.
6. Submit a duplicate ID/version and invalid, modified, or untrusted-key archives; expect explicit duplicate or validation failures and no installable catalog entry.

Expected result: only the exact verified archive version approved by a curator becomes installable within its account.

## Validate Catalog and Installation

1. Browse the catalog as an account member and confirm public Grafana and private entries show their source, version, and trust distinctly.
2. Inspect the shared template; confirm public values and secret field names/types appear while secret values do not.
3. Install the approved private version to the opted-in stack, then to the non-opted-in stack as an authorized stack admin.
4. Verify the installed archive digest, signature, origins, and additional asset checks before the plugin becomes active. Confirm org-targeted settings are applied only to the chosen organization while plugin code is stack-wide.
5. Attempt install from the unregistered host, with a revoked entry, with an invalid signature, and with a missing/corrupt additional asset. Expect an actionable sanitized error and the existing active version to remain available.
6. Install a valid Grafana-signed public plugin without adding Grafana keys to the account.

Expected result: approved entries install only from their associated source; failed retrieval or verification does not replace a working plugin.

## Validate Trust, Pins, Provisioning, and Audit

1. Add and rotate account public keys with an overlap period; verify artifacts from each still-active key, then reject one signed by a revoked key.
2. Designate one internal plugin ID and verify the exception applies only to that ID and stack account. Confirm unrelated unsigned plugins remain rejected and global unsigned configuration is unchanged.
3. Enable account-wide provisioning on one stack only. Approve a newer version and confirm only the opted-in stack receives an update job.
4. Pin the plugin on one stack, approve another version, and confirm the pinned installation remains at its selected version until the pin is changed or cleared.
5. Revoke a version and verify new installs/updates are blocked while existing installations are reported for administrator action and remain installed.
6. Review audit events for submission, decision, install/update, pin, provisioning opt-in, and policy changes. Verify no secret, artifact content, account ID, or custom source URL appears in product telemetry labels/payloads.

## Targeted Automated Validation

Run relevant backend and frontend tests after implementation:

```bash
go test ./pkg/plugins/manager/...
go test ./pkg/services/pluginsintegration/pluginhub ./pkg/api
pnpm exec jest --no-watch public/app/features/plugins/admin
```

Add integration/contract test commands for the concrete control-plane client and its test server. The automated tests should include account isolation, role separation, origin and digest enforcement, secret redaction, staged update rollback, and air-gap suppression.

