# Validate external Actions secrets

Use this guide on the implementation build. It defines acceptance trials for the new interfaces. The planning checkout does not supply the feature or the proposed integration fixture.

## Prepare the pilot

1. Follow `docs/build-setup.md`. Install Git LFS for integration tests. Use a disposable Gitea database, a compatible runner, a TLS-enabled Vault with KV v2, AppRole and a disposable dynamic credentials engine, and an AWS test account with STS, Secrets Manager and a customer-managed KMS key. Enable provider auditing. Use the provider authorization and freshness prerequisites in [research.md](research.md).
2. Build and start Gitea from the repository root. Complete local installation and register the runner. Create an organization, two repositories, an owner, a repository maintainer, and a fork owned by another account.

   ```sh
   make build
   ./gitea web --config custom/conf/app.ini
   ```

3. With the default configuration, run a stored-secret workflow and a separate external-reference workflow. The former succeeds. The latter fails before any provider call. Enable `EXTERNAL_SECRETS = true` under `[actions]` in that configuration and restart. Allow the test backend's exact host/IP and port under the instance outbound policy.
4. As owner, open **Organization → Actions → Secret backends**. Create `vault-prod` with its AppRole configuration. Store two unique disposable canaries in Vault at KV paths for payments and billing under the field `password`. Grant both exact paths to the deployment repository for production. Configure distinct provider workload policies for the two repositories. Use provider-side canary checks that report only success or failure.

## Deploy and inspect

Use this step in a reusable workflow job with a declared string input `service`, `environment: production` and a compatible runner label. Invoke the workflow from the deployment repository with `payments` and `billing`. Approve the named environment for each attempt as described in the [workflow contract](contracts/workflow.md).

```yaml
- name: Check deployment credential
  env:
    DEPLOY_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}
  run: |
    test -n "$DEPLOY_PASSWORD"
    printf '%s\n' "$DEPLOY_PASSWORD"
```

Inspect the retained log for masking and the job summary for authorized reference metadata. Verify correct values using the disposable target service. Use an offline canary scanner on the database, log storage, outputs, uploaded summaries, audit and diagnostics. Report matches by location only. Both jobs must pass and the scan must find zero resolved values or issued credentials.

## Exercise the boundaries

| Trial | Expected observable result |
| --- | --- |
| As maintainer, open management settings and attempt each REST operation in the [management contract](contracts/management.md). Rotate the saved connection credential as owner. | Only the owner can inspect or change configuration. No response or form contains stored credentials. Audit identifies actor and scope. |
| Use a third service, missing key or missing input. Queue a job without approval. Repeat from a fork PR including a base-context event, called workflow and rerun. | No step starts or token is delivered. For local authorization/trust failures the provider sees zero calls attributable to that request. A missing field found during a permitted read fails the whole batch. |
| Grant both repositories locally and deny the second workload at the provider. Repeat for a job without an environment. | The granted workload succeeds. Other identities cannot borrow its authority. Audit distinguishes the named environment from explicit absence. |
| Resolve a disposable reference twice in one attempt using the resolver fixture and a controllable clock. Change its current version between calls at 5 seconds and again after 61 seconds. Revoke access immediately after a successful read. Repeat with AWS AWSCURRENT and a KMS-denied workload. | Only the latest authorized field is delivered. Reuse requires positive current proof. Revocation denies the first later read. Rotation lag corresponds to provider activation and first delivery. |
| Start two dynamic jobs on the same path. Cancel one, rerun it, and deny renewal for the other. Interrupt cleanup and restart Gitea before restoring the backend. | Distinct leases for all attempts. Cancellation releases only its lease, lost renewal stops the job by expiry, and outstanding releases reconcile or expire. Audit explains each transition. |
| Request direct access with opt-in off, with only read permission, and with a provider unable to enforce field or terminal limits. Then use a backend qualified for direct access, read the permitted resource and end the job. | Unsupported requests fail before issuance. The qualified backend permits only the exact grant and rejects the credential immediately after job termination, including during cleanup outages. |
| Check health for a reachable endpoint with denied workload reads, then an unavailable endpoint. In the controlled transport fixture, change DNS between save and dial and return a redirect to a blocked destination. | Last check time and status update independently of read rights. The blocked listener observes zero connections, including during authentication, renewal and release. |
| Remove a grant or connection between queueing and dispatch, and during a paused backend read. Compare owner audit, authorized job summary and metrics to the recorded provider calls. | Queued or in-flight work cannot deliver under the old grant. Counters and lease outcomes agree, and unauthorized viewers cannot retrieve reference metadata. |

## Repeatable checks

Run the named integration suite once implemented. Its fixture should drive actual REST and runner entry points with a controlled backend, synchronize changes at named operations, and advance a test clock for expiry. Confirm that Go reports a matching test executing. Use live providers for backend-specific enforcement and consistency trials.

```sh
make test-integration#TestActionsExternalSecrets
make test-migration
make generate-swagger
make swagger-validate
make lint-go lint-templates
```

Record pass/fail for each provider and each SC-001 through SC-005 in the pilot results. Remove test roles, grants and canaries, stop the runner and dispose of the pilot database after the trials.

## Pilot record

The local pilot used Vault 1.19.5 over TLS, PostgreSQL 16 for dynamic credentials, and the host executor of the companion runner. Apply `contrib/actions-external-secrets/runner.patch` to runner revision `0a81cff839c0ff2d4ecbed0a8daa0a3ca56b8242`. Enable `runner.external_secrets: true` for a qualified runner. The configuration guide patch applies to documentation revision `7514b72fa3341a2a1dcf9725b67345cd02628451`.

| Criterion | Vault | AWS Secrets Manager and KMS |
| --- | --- | --- |
| SC-001 | Two dispatches used one reusable workflow and selected the password from different service paths. Both host jobs checked the expected digest. Uploaded logs and summaries passed the canary scan. | Unqualified. A live AWS account, workload roles and customer-managed key were unavailable. |
| SC-002 | Controlled runner checks cover missing grants, named environments, missing fields and grant withdrawal during a read. The live pilot recorded separate workload AppRoles for two repositories and for the absent environment. Vault denied the second repository and the absent environment even after both received local grants. | Unqualified. The SDK fixture checked session tags, source identity and the restricted session policy. |
| SC-003 | Live KV rotations inside and outside 60 seconds delivered the new versions. The first read after the workload policy was revoked failed. The run recorded both rotation observations. The controlled clock also exercised a validated cache hit. | Unqualified. The fixture checked exact version plus AWSCURRENT, KMS denial, generation changes and controller outages. No live coordinated writer was available. |
| SC-004 | A real host job obtained a dynamic PostgreSQL credential. Blocking heartbeat responses stopped its process before the late marker. Cleanup removed its lease record. Two overlapping assignments and a retry obtained three distinct PostgreSQL passwords. Cancelling one closed only its lease, and all three were reconciled at termination. | Unqualified. No live STS sessions or controller permits were issued. |
| SC-005 | The management and transport fixtures checked owner access, stale health observations and zero calls to a blocked destination. The Prometheus scrape verified organization participation, allow and deny counters, and the exported label names. Reference decisions and lease transitions use server-owned audit records. | Unqualified. No live endpoint or independent provider audit trail was available for comparison. |

The direct-access fixture uses a controlled HTTPS tool authority. It checked successful field projection and denied sibling-field reads, backend-policy withdrawal, disconnected introspection and post-termination reads. A production tool issuer must separately demonstrate backend field projection, audience binding, per-read authorization and terminal-state denial. No external tool service or container executor was qualified in this pilot.


The named integration suite ran against SQLite, PostgreSQL 16 and MySQL 8.4. The MySQL run used the database issue indexer in place of the CI Elasticsearch service. The SQLite migration suite, Go and template lint, Swagger validation and the full build passed. The repository's database workflow also defines SQL Server coverage. Its hosted result was unavailable in this working-tree run.

The Vault audit log contained zero plaintext occurrences of either reusable-workflow canary. PostgreSQL reported zero remaining Vault-created roles. The disposable Vault server, database and object-storage containers, and pilot credentials were removed.
