# Quickstart: Validate External Secret Backends

This guide validates a connection, its repository/environment/path policy, Actions job resolution, masking, fail-closed behavior, and audit output. It is intended for the implementation's test suite and a local Gitea development instance.

## Prerequisites

- Go and frontend dependencies installed as described in [docs/build-setup.md](../../docs/build-setup.md).
- A local Gitea instance with Actions enabled, a test organization, one repository, and a registered Actions runner.
- An integration test fake for Vault and AWS Secrets Manager. Tests must not require production provider credentials.
- For the browser flow, run the frontend and backend with `make watch` or build with `make build`.

## Automated validation

Run provider, parser, migration, and resolver tests:

```sh
go test ./services/external_secrets ./modules/actions/jobparser ./models/actions ./modelmigration/v29 ./services/cron
go test ./services/actions -run '^Test(ExternalSecret|ResolveExternalSecrets)'
```

Run the focused Actions integration suite against the default SQLite test database:

```sh
make test-integration#TestExternalSecretsSettingsOwnerAndFeatureGate
```

The focused suite should cover these scenarios with fake provider endpoints:

1. An owner creates and tests Vault and AWS connections; saved authentication fields are not returned on edit.
2. A matching repository, environment, and path resolves the requested latest key into the job's secret context.
3. A repository, environment, or dynamic path outside the grant is denied before the fake provider receives a read request.
4. A current policy check occurs before a same-job cache hit; expired values are fetched again.
5. An external fork pull-request job receives neither resolved values nor passthrough credentials.
6. Provider unavailability, missing key, invalid reference, or denied read fails task preparation before runner steps begin.
7. A value is masked in job logs and absent from logs, job summaries, audit records, and database resolution metadata.
8. A renewable lease is renewed while active and released at completion; failed renewal or observed revocation cancels the job.

Expected outcome: the unit and integration commands exit successfully, denied requests have no provider read, and all persisted history contains identifiers and outcomes only.

## Local owner workflow

1. In the development configuration, set `ACTIONS.EXTERNAL_SECRETS_ENABLED = true` and start Gitea.
2. Open the test organization's **Settings → Actions → External Secrets** page as an organization owner.
3. Create a Vault connection against the test fake using its configured OIDC audience and role; verify the health indicator.
4. For Vault KV v2, grant the test repository and `production` environment access to `secret/data/apps/acme/demo/database`; include the mount and `data/` segment in workflow paths.
5. Add the workflow declaration from [the workflow contract](contracts/workflow-reference.md), set the job environment to `production`, and run it on the registered runner.
6. Confirm that the requested secret is available under `secrets.DATABASE_PASSWORD`, masked in output, and represented in job history without its value.
7. Narrow the grant to a different path and start a new run. Confirm it fails before workflow steps and the provider fake records no read.
8. Disable the connection and start another run. Confirm resolution fails closed.

Expected outcome: allowed runs use the current fake provider value; denied, disabled, or unavailable cases fail before steps; owner history shows the connection, path, repository, environment, job, and sanitized result.

## Configuration and network checks

1. Repeat a connection test with a host denied by the configured egress policy. Verify the save/test operation rejects it before any fake provider request.
2. Disable `ACTIONS.EXTERNAL_SECRETS_ENABLED` and verify that connection routes and workflow resolution are unavailable while existing Gitea-managed Actions secrets continue to work.
3. Change the fake provider value or version and start a later job. Verify the next eligible read sees the current version after the 60-second maximum cache lifetime.
