# Validate external secrets for Actions

Run this guide against the implementation build. Use a disposable Gitea instance, Go and frontend tooling from `docs/build-setup.md`, Git LFS, a compatible runner and two private repositories in one pilot organization. Create separate owner, maintainer and job-viewer accounts. Use unique disposable canaries for each provider. Keep shell tracing and provider debug logging off.

## Start Gitea

From the repository root:

```sh
make help
make build
./gitea web --config custom/conf/app.ini
```

Complete local installation, enable Actions and register the qualified runner. Initially leave external secrets at their default. Verify a stored-secret job succeeds and an external-reference job receives nothing. Check provider audit records for zero Gitea calls. Stop the server, set the following in the existing Actions section and restart with the same command.

```ini
[actions]
ENABLED = true
EXTERNAL_SECRETS = true
EXTERNAL_SECRETS_REUSE_WINDOW = 60s
```

## Prepare the two backends

Use verified HTTPS endpoints allowed by instance security policy. On Vault, enable auditing, create separate AppRoles for the two repository/production identities, seed KV v2 and allow the first identity to read its payments path. Give the second identity a backend policy that denies that path. Install the qualified projected-field engine for the direct-access scenario and a dynamic test engine with bounded leases and correlation-based cleanup. On AWS, prepare an isolated account/region, workload IAM roles, test SecretString JSON, CloudTrail, and the operator-owned rotation writer and strong state table from [research.md](research.md). Confirm independent backend authorization and audit access with the operator.

As owner, create each connection under Org → Actions → Secret backends. Add an exact grant for the payments path and password key for each test repository in production. Confirm reachability and check time after the scheduled probe. Submit the same edit as maintainer in both the UI and REST API. Expect denial, unchanged revision and an attributed failure record. Save a policy-forbidden endpoint and expect rejection. In the integration fixture, retarget DNS and return a redirect after an allowed save. Assert that neither the forbidden destination nor its probe endpoint received a connection.

## Run a trusted deployment

Commit the following to a reviewed branch as `.gitea/workflows/deploy.yml` in the first repository. Supply the qualified runner's label in place of `pilot`. Review the immutable revision and authorize it under the connection's trust policy.

```yaml
name: Payments deployment check
on:
  workflow_dispatch:
    inputs:
      service:
        required: true
        type: string
jobs:
  deploy:
    runs-on: pilot
    environment: production
    env:
      DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}
    steps:
      - shell: bash
        run: test -n "$DB_PASSWORD"
```

Dispatch with service `payments`, approve this attempt for production, and verify success. In a disposable pilot, authenticate to a test destination with the injected credential to confirm it is current without printing it. Repeat with the env declaration in a reusable workflow receiving the caller's input. Repeat on AWS with its connection and exact granted ARN. Confirm Gitea and backend audit records correlate the attempt, caller repository and environment.

| Exercise | Observable result |
| --- | --- |
| Select an ungranted sibling, wrong key, missing input or wrong environment. Include a valid reference alongside the invalid one. | Terminal failure before any step. Invalid grant requests produce zero secret reads. A backend failure after an authorized partial batch delivers nothing and releases acquired leases. |
| Try the second repository with matching Gitea grant but denying backend policy. Remove environment approval or run from a fork, privileged PR trigger, rerun or untrusted caller. | Backend denies its own read in the first case. Untrusted jobs cause no backend read or credential issuance. Fresh attempts cannot reuse earlier approvals or registrations. |
| Use two references with identical authority. Rotate to a second canary within 60s between resolutions using the provider fixture's synchronization barrier. Repeat after revocation and Gitea grant withdrawal. | First subsequent delivery uses the current canary or fails. No stale value is returned. A pending AWS change, mismatched version or unavailable authority table fails closed. |
| Start two concurrent dynamic jobs. Cancel one, complete one, then repeat for timeout, job failure, runner loss and server restart. Disconnect the backend during release or renewal. | Independently authorized leases. Reachable backend confirms release on every terminal path. During outage renewal stops, runner stops dependent work by confirmed expiry and backend lease expires. |
| Explicitly request a token with owner opt-in off, then on for the Vault projection engine. Read the projected field, a sibling field, raw path and a previous version directly with that token. Withdraw the grant while the job runs and repeat an allowed read. | Only the enabled, live, exact field succeeds. Backend denies after withdrawal, job end and loss of the live validation service. AWS rejects issuance. |
| Print the disposable canary and token to job output in the runner qualification fixture. Exercise debug logs, outputs and summaries. Inspect retained DB, queue, log store, diagnostic and audit snapshots for those exact strings using a local canary file kept outside Gitea. | Masks are installed before the first output. Zero retained matches. Ordinary viewer sees the resolved reference alias, owner sees authorized path metadata. Neither sees values or usable handles. |
| Rotate without dispatching. Inspect operator metrics before and after the next request. | Pending rotation and idle period are visible. First current resolution records elapsed time once. Volume, validated cache hits, adopting organizations and leased usage agree with fixture counts. |

## Repeatable repository checks

Implement a focused integration suite named `TestActionsExternalSecrets` covering owner API, real task claim, audit and provider call counts with controlled clocks. From the repository root run:

```sh
make test-integration#TestActionsExternalSecrets
make test-migration
make generate-swagger
make swagger-validate
make fmt
make lint-go
make lint-templates
```

Require the named test to execute and pass. Use backend audit and actual destination authentication for both provider pilots in addition to the deterministic suite. Keep snapshots and audit exports access-controlled.
