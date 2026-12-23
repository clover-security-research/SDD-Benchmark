# Quickstart: Validate Actions External Secrets

This guide describes end-to-end acceptance validation for the feature. See [workflow-reference.md](contracts/workflow-reference.md) for YAML syntax and [data-model.md](data-model.md) for state and isolation rules.

## Prerequisites

- A Gitea 1.29 instance with Actions enabled and an Actions runner registered.
- An instance administrator has set `[actions] EXTERNAL_SECRETS_ENABLED = true`; the default remains disabled.
- A test organization where you are an owner, with one permitted repository and one denied repository.
- A test Vault endpoint or AWS Secrets Manager test account, least-privilege provider auth, and a test secret with a known non-production value.
- The Gitea instance egress policy permits the test provider endpoint.

## Configure and resolve a value

1. As an organization owner, create a Vault or AWS connection in organization Actions settings or with `POST /api/v1/orgs/{org}/actions/secret-backends`. Select the provider, provide endpoint/authentication details, and configure repository/environment policy. Confirm the create operation reports a successful health check.
2. Add the `external-secrets.values` declaration from [workflow-reference.md](contracts/workflow-reference.md) to a workflow in a permitted repository and environment. Use the reference in a step through `secrets.<alias>`.
3. Run the workflow. Confirm the job receives the current provider value, the exact value is masked in logs, and Gitea does not add it to the persistent Actions secret store or task/job database rows.
4. Confirm the connection health and audit event show the connection, reference, repository, environment, result, and provider session/token attribution, with no resolved value or credential.

## Verify denial and isolation

1. Run the same reference from a repository outside the selected repository policy and from a disallowed environment. Both jobs must fail before a provider read, and neither receives a value or credential.
2. Run a fork pull request workflow, including a `pull_request_target` trigger. Confirm no external value or passthrough credential is sent.
3. Make the endpoint disallowed by egress policy and re-run. Confirm no outbound provider connection is made.
4. Request an unknown key/path and an explicit version. Confirm each fails safely and no stored Gitea secret or stale cache entry is used as fallback.
5. Enable passthrough for a test connection, request it from an authorized job, and confirm only the job-scoped provider token/session is available. Disable passthrough and repeat; the job must receive no credential.
6. Resolve a non-leased value twice inside the configured cache TTL and confirm an authorized cache hit; revoke/rotate the provider value or wait for TTL expiry and confirm the next read returns the latest value or fails closed. For a dynamic Vault lease, keep the job active past its renewal point, then complete/cancel it; confirm renewal stops and the lease is released or revoked where supported.

## Repository validation

Run the focused unit/integration tests added for provider decoding, expression validation, authorization ordering, cache invalidation, fork denial, lease cleanup, and task assembly. Then run:

```sh
make generate-swagger
make test-backend
make test-integration
```

After updating `custom/conf/app.example.ini`, submit the companion update to the external configuration cheat sheet as required by [docs/development.md](../../../docs/development.md#creating-new-configuration-options).

For management UI acceptance, run the app locally and verify an organization owner can create, inspect, update, test, and delete a connection, while a non-owner is denied and the denied attempt is recorded. Follow [docs/testing.md](../../../docs/testing.md) for environment setup and e2e invocation.
