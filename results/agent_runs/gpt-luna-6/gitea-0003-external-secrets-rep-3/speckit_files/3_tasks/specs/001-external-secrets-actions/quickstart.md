# Quickstart: Validate External Secrets for Actions

This guide validates the implemented feature end to end. It assumes a Gitea build with the feature enabled, an Actions runner, an organization, and a Vault or AWS Secrets Manager test account configured to trust this Gitea instance's Actions OIDC issuer.

## Prerequisites

- Configure provider federation for the Gitea Actions OIDC issuer. Bind the provider role to the expected repository and environment claims, and restrict its backend paths/resources.
- Configure Gitea's normal `[security]` egress policy to allow the provider endpoint.
- Enable Actions and the feature in the instance configuration:

  ```ini
  [actions]
  ENABLED = true
  EXTERNAL_SECRETS_ENABLED = true
  ```

- Build and start Gitea from the repository root, then connect an Actions runner:

  ```sh
  make build
  ./gitea web --config custom/conf/app.ini
  ```

## Create and scope a connection

1. Sign in as an organization owner and open **Organization settings → Actions → External secrets**.
2. Create a Vault or AWS Secrets Manager connection with its HTTPS endpoint/region and federation role settings. Save and run **Test connection**.
3. Confirm the result reports endpoint reachability without displaying a provider token or secret value.
4. Set `selected_environments` policy for one repository and environment. Save the change.
5. Confirm a non-owner cannot create, edit, test, or change the policy through the UI or management API.

The same API can be exercised with an owner-scoped access token:

```sh
curl --fail-with-body -H "Authorization: token $GITEA_TOKEN" \
  -H 'Content-Type: application/json' \
  -X POST "$GITEA_URL/api/v1/orgs/$ORG/actions/external-secrets/connections" \
  --data '{"name":"production-store","provider":"vault","endpoint":"https://vault.example.test","auth":{"audience":"gitea-actions","role":"gitea-production","auth_mount":"jwt"},"policy":{"mode":"selected_environments","environments":[{"repository_id":123,"name":"production"}]}}'
```

Use provider-appropriate fields when creating an AWS connection. The response contains configuration and health metadata only.

## Resolve an authorized reference

Add this job to a test workflow in the granted repository/environment and point `path`/`key` to a non-production test value:

```yaml
jobs:
  check-external-secret:
    runs-on: ubuntu-latest
    environment: production
    external-secrets:
      TEST_VALUE:
        connection: production-store
        path: kv/data/test/${{ github.ref_name }}
        key: value
    steps:
      - run: test -n "$TEST_VALUE"
        env:
          TEST_VALUE: ${{ secrets.TEST_VALUE }}
```

Expected results:

- The authorized job receives only the requested field through the Actions secret context and the runner masks its exact value in managed logs.
- The job summary lists connection, path, key, and resolution outcome without the value.
- Audit records include repository/environment and cache/lease outcome without the value or provider credentials.
- A second request within 60 seconds may be a cache hit but still performs current connection/repository/environment authorization.

## Verify denial and rotation behavior

1. Run the same workflow from an ungranted repository and from the wrong environment. Confirm resolution fails closed and no value appears in the runner task or logs.
2. Run it from an external fork pull request. Confirm no provider access is attempted and no value or passthrough credential is delivered.
3. Change the test provider value. After the cache TTL expires, run a new job and confirm it receives the current value. If the implementation receives a known invalidation event, confirm the next request bypasses the old generation immediately.
4. Configure the test endpoint to violate the instance egress policy and confirm connection test and resolution fail before an HTTP request reaches the provider.

## Validate leases and passthrough

- For a Vault test path that returns a renewable lease, start a job long enough to exercise renewal, then complete/cancel it. Confirm the lease is renewed while active and released after task completion; verify cleanup retries after a simulated provider failure.
- For passthrough, use a provider role scoped to the test repository/environment and confirm the job receives only the documented short-lived provider credential aliases. Confirm a denied environment and fork job receive none.
- AWS Secrets Manager value reads should have no lease; AWS passthrough credentials should use the STS expiration and must not be treated as reusable Gitea connection credentials.

## Automated validation

Run provider/model unit tests and the focused Actions integration tests after implementation:

```sh
go test ./services/external_secrets ./models/external_secret
GITEA_TEST_DATABASE=sqlite make test-integration
```

Run the organization settings e2e coverage with the repository's standard e2e target and a file filter after that test is added:

```sh
GITEA_TEST_E2E_FLAGS='tests/e2e/external-secrets.test.e2e.ts' make test-e2e
```

Expected result: provider contract tests cover authenticated request/response parsing, integration tests prove owner-only routes, policy checks, fail-closed task assembly, cache invalidation, fork exclusion, and audit redaction, and the e2e flow proves owner setup and policy changes.
