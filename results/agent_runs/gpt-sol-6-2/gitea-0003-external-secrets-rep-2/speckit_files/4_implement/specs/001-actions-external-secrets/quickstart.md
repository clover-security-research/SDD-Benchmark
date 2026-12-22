# Validation quickstart

Run after implementation from the repository root. Use Go and Node/pnpm versions required by the checkout, a disposable Gitea instance with SQLite, a compatible registered runner, an isolated Vault server and an isolated AWS account or sandbox role. Provision provider policies for two repositories and a protected environment. Use test data and route only approved fixture destinations through instance egress policy.

```sh
make help
make build
go test ./services/actions/ ./modules/actions/jobparser/ ./modules/egress/...
make test-integration
```

Start the built instance with `./gitea web --config /path/to/test/app.ini`. Start with external secrets off and verify stored Actions secrets work while external declarations fail. Set `[actions] EXTERNAL_SECRETS = true` in the disposable config and restart. Connect both providers, set exact grants and use the [workflow contract](contracts/interfaces.md) with a reusable workflow whose caller supplies the service input.

| Scenario | Procedure and expected outcome |
| --- | --- |
| Owner onboarding | As owner, create both connections, wait for the recorded health result, grant an exact path, approve an eligible protected job, then run it. A non-owner receives a denial in both interfaces. A job prints a disposable sentinel and shows a mask and a value-free reference summary. Time first-attempt onboarding with prepared provider trust. At least 90% must succeed within 15 minutes. |
| Scope and egress | Repeat with another repo/environment, an unapproved or stale approval, an unmatched path, a fork PR, a fork rerun, a privileged fork event and a backend-policy denial. Repeat with a mixed valid/invalid request and edit a grant or transfer the repository while preparing. No denied job receives a value or credential. Backend records identify the scope on provider denials. Use controlled DNS and redirect fixtures and confirm zero connections to prohibited destinations. |
| Rotation and reuse | In a qualified Vault profile warm the entry with the first job, then dispatch 19 more jobs inside the same 60-second window and count reads in backend audit. Expect fewer value reads than jobs and fresh authorization decisions for each. Change or delete the current version and independently revoke policy while warm. The next resolution gets the new value or fails. Repeat AWS rotation and check each resolution reads AWSCURRENT. Disconnect the backend and confirm preparation fails without cached fallback. |
| Lease lifecycle | Run two jobs against the same renewable Vault path, prove their credentials are distinct, cancel one and observe the other continuing. Exercise completion, cancellation, timeout, renewal failure, manual revocation and a temporary release outage. Healthy release completes within 30 seconds. During outage verify visible retries and bounded expiration. |
| Direct tool and records | From a certified runner request Vault passthrough and read one allowed path. Verify another path is denied and the credential fails after termination. Repeat on an uncertified runner and with passthrough disabled, expecting preparation failure. Inspect persistent records, logs, audit and summaries for absence of all disposable credential strings and handles, then verify usage and rotation metrics. |

## Configure provider trust

In **Organization → Settings → Actions → Secret backends**, create a connection using an HTTPS origin. Add the provider destinations to the instance egress policy as needed. If you use strict policy with AWS, allow both the regional STS and Secrets Manager hosts. A successful health check confirms HTTPS reachability. Test a granted and an ungranted read to verify authorization before using a production secret.

- **Vault** uses configuration such as `{"auth_mount":"jwt","role_prefix":"gitea"}`. Configure the JWT auth method with issuer `<Gitea URL>/api/actions/external-secrets` and JWKS URL `<issuer>/jwks`. Bind the role audience to `gitea-external-secrets:<connection ID>` and bind the `organization_id`, `repository_id` and `environment` claims. Use the role name `<prefix>-<organization ID>-<repository ID>-<environment>`, with `none` for jobs without an environment. Grant read access to the exact KV v2 data path, for example `kv/data/services/billing`. Map the `claim_id` and `job_id` claims for backend auditing.
- **AWS** uses the regional HTTPS origin `https://secretsmanager.<region>.amazonaws.com` and configuration such as `{"region":"us-east-1","role_arn":"arn:aws:iam::123456789012:role/gitea-secrets"}`. Supply the bootstrap credential as JSON with `access_key_id` and `secret_access_key`, plus `session_token` for temporary credentials. The bootstrap principal needs permission to assume the role with session tags and source identity. Require `gitea-org`, `gitea-repo` and `gitea-environment` as request tags in role trust. Require matching principal tags in resource authorization and configure any required KMS access in IAM. Enter the full secret ARN with its generated suffix in the grant. Store the requested field as a string in the current JSON secret value.
- **Vault reuse** requires `"cache_kv":true`, consistently routed active-node requests, and parameter-independent ACLs. The scope role needs to check its own read capabilities and read KV v2 metadata for the relevant paths. Leave reuse disabled for deployments with additional policy decision layers or consistency guarantees you have not validated.
- **Vault dynamic reads** use exact paths in the connection's `dynamic_paths` array. Configure backend roles with revocable, renewable leases and a hard maximum lifetime of five minutes. Include the exact path in the Gitea grant. The scope role must be able to renew and synchronously revoke issued leases. Use a service token with sufficient lifetime to perform cleanup.
- **Vault passthrough** requires explicit enablement on the connection. Provision a Vault ACL policy and token role named `gitea-<organization ID>-<repository ID>-<environment>-<digest>`, where `digest` is the first 16 lowercase hex characters of SHA-256 over the eligible exact KV paths sorted and joined by newline, with no trailing newline. The ACL policy must use JSON with `path` entries containing only `{"capabilities":["read"]}` for each eligible path. Configure the token role to issue a nonrenewable service token with the named policy and no default or identity policies, and a hard maximum TTL of three minutes. Grant the Gitea workload role access to read that policy and create, check, and revoke the child token. Keep the workload role out of the runner.
- **Certified runner passthrough** requires an administrator to enforce job egress for the Vault origin and certify the authenticated runner UUID. In `EXTERNAL_SECRET_RUNNERS`, enter `<runner UUID>=<fingerprint>`. Compute the lowercase SHA-256 hex fingerprint over the normalized endpoint, instance egress mode, and instance allowed host list separated by newlines with no trailing newline. The runner must advertise `external-secret-binding-v1` and `external-secret-egress-v1:<fingerprint>` and enforce its corresponding network policy for the entire job. Use one managed runner registration per certified policy. Confirm that its job-only `VAULT_TOKEN` is masked and that requests to other destinations are blocked.

Under **Repository → Settings → Actions → Protected environments**, enter the full protected refs, such as `refs/heads/main`. A job declaring that environment waits for a decision. An organization owner other than the initiator must approve the selected job attempt. Changing the environment policy or rerunning the job requires a new decision. Use `inputs.<name>`, `matrix.<name>`, or `github.repository_id`, `github.sha`, and `github.ref_name` in resource paths. An interpolated value must fit into a single path component.

## Troubleshooting

- **Health unknown** means the configuration has changed or there is no probe result yet. **Unreachable** indicates a DNS, transport, certificate or egress problem. Verify the instance allow rules and provider certificate for the configured origin.
- **External secret denied** indicates a scope, grant, runner, approval or claim check failed. Verify the organization still owns the caller repository and that a single grant covers the repository, environment and exact path.
- **Provider failed** indicates scoped login, access, response validation or credential lifetime could not be confirmed. Use Vault or AWS audit records to check the workload identity. Gitea records a sanitized outcome.
- **Lease lost** means Gitea could not reconcile a credential from an interrupted process. Check the provider-side expiry and run a new attempt after restoring service.

## Release evidence

The worktree was tested with SQLite, Vault 1.21.4, PostgreSQL 17 for Vault's database secrets engine, and Gitea Runner 2.3.0 in host mode. The ordinary runner executed a Vault-backed job and its downloaded log contained the masked output. A runner protocol fixture exercised certified capability negotiation and used the resulting passthrough token against Vault.

| Criterion | Evidence and remaining qualification |
| --- | --- |
| SC-001 | Automated Vault onboarding and delivery passed. The timed multi-participant pilot with both providers remains open. |
| SC-002 | Tests covered exact grant matching, repository transfer, stale delivery revisions and environment decisions, privileged fork denial, sanitized API responses and job summaries, and actual runner log masking. Production-equivalent AWS trust and certified runner egress remain open. |
| SC-003 | Live Vault KV rotation was delivered on the next job. The controlled provider tests also covered warm ACL denial, deletion, recreation, outage, scope isolation, and AWS AWSCURRENT reads. Live AWS rotation remains open. |
| SC-004 | Live Vault-issued PostgreSQL credentials became unusable within 30 seconds of completion and cancellation. Releasing one credential left the other job's credential usable. The fixture tests covered renewal, release retry, and process-loss reconciliation. |
| SC-005 | The 20-job controlled Vault test performed one value read and checked live authorization and version metadata for each job. |
| SC-006 | The integration tests verified scoped, sanitized records and credential omission. Direct HTTPS tests verified that prohibited resolved addresses and redirect targets received no provider request. |

To repeat the live scenario, use a disposable TLS Vault instance with its certificate trusted by the test process. Set `GITEA_TEST_VAULT_ENDPOINT` and `GITEA_TEST_VAULT_ROOT_TOKEN`. Set `GITEA_TEST_VAULT_PG_ADDR` and `GITEA_TEST_VAULT_PG_PASSWORD` for the disposable PostgreSQL server and `GITEA_TEST_REAL_RUNNER` to the runner binary to include dynamic release and masking.

```sh
go test -run '^TestActionsExternalSecretVaultLive$' ./tests/integration/
```
