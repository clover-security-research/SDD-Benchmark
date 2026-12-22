# Validate Actions external secrets

Run after implementation on a disposable Gitea instance. Use an upgraded runner, an organization with two repositories and a fork, and a disposable Vault and AWS account or isolated AWS test resources. Use distinctive test values. Never use production credentials.

## Start the pilot

1. From the repository root run `make build` and start with `./gitea web --config /absolute/path/to/pilot.ini`. Configure SQLite through the installer if needed. Register the runner with the pilot organization.
2. Verify stored Actions secrets work and external management is unavailable with the default config. Add the settings in the [interface contract](contracts/interfaces.md) to `pilot.ini` and restart.
3. Provision Vault JWT roles bound to the pilot repository and environment with exact KV v2 read paths, a renewable dynamic engine role and a short-lived revocable passthrough role. Enable Vault audit. Provision an AWS test secret encrypted by a customer-managed KMS key and a scoped tagged role session. Enable CloudTrail for the test calls. Limit the allowlist to the Vault and regional AWS destinations.
4. In organization settings create the connections and grants. Create a repository environment and designate a reviewer. Use the contract workflow declaration in a reusable workflow called with two service inputs. Add a step that compares the received value against a test expectation and prints only the comparison result. Give a stored Actions secret the same alias and check both contexts resolve independently.

## Run the acceptance checks

| Scenario | Action and expected result |
| --- | --- |
| Authorized resolution | Approve the environment and run both inputs. Each job receives only its selected key, and backend audit shows the caller repository and verified environment. Repeat for AWS, including the KMS-backed read. |
| Denial and isolation | Run with an ungranted path, another repo, missing approval, missing key, or denied provider policy. No step runs and the job gets no values. Gitea-denied requests make no provider call. Repeat on a fork, a fork rerun and a reusable workflow. Exercise concurrent authorized and unauthorized attempts and a partial resolution failure. |
| Endpoint and ownership | Try to create or update via UI and API as a non-owner and as an owner with a blocked endpoint. Then block a saved endpoint, run a job and wait for the next health cycle. Verify zero requests at the blocked destination. |
| Rotation | Run once, then rotate or revoke and trigger a second job within 60 seconds. With Vault, verify the first post-change read returns the new value or fails. With AWS, verify the first read after the change takes effect in the configured region. Record change-to-effect timing and provider visibility separately. |
| Lease and passthrough | Run a long job against renewable Vault credentials. Confirm renewal and release on success and cancellation. Revoke another lease and observe cancellation on confirmation. Block renewal/control traffic and verify both local stop and provider expiry. Opt in to passthrough and verify allowed reads succeed and other paths and writes fail. Disable opt-in and repeat, then request AWS passthrough and verify denial before steps. |
| Observability | Compare a successful, denied and unreachable attempt against owner audit, health timestamps and job summaries. Search persisted Gitea logs, records, audit and summaries for distinctive test values and credentials. Expect zero matches. Confirm aggregate adoption, resolution, reuse and lease metrics. |
| Pilot usability | Have participating owners and maintainers configure a connection and run a workflow without assistance. Record completions and verify at least 90% finish without copying a value into Gitea. |

Run the planned automated coverage after implementation:

```sh
go test ./services/actions/... ./routers/api/actions/runner/... ./modules/actions/jobparser/... ./modules/egress/...
make 'test-integration#TestActionsExternalSecrets'
make lint-go lint-templates
```

The focused integration test is a planned addition. Use fake providers and a controllable clock for deterministic egress, rotation and lease tests. The live pilot verifies provider policy and audit behavior.

## Runner baseline

The server pins the workflow parser and Connect runner protocol in `gitea.dev/actionslib v1.5.2`.
[Gitea Runner v5.4.1](https://gitea.com/gitea/runner/releases/tag/v5.4.1) uses that baseline at
`bb6d793cb984cca3165cb36005a0675bd75b45a0`. The baseline lacks the external-secret delivery and deadline contract required for the pilot.
Runner v6.1.0 uses Actions library v1.7.1, which also lacks that contract.

## Implementation verification

Local HTTPS provider checks cover Vault key selection and lease operations, AWS per-read STS scoping, destination policy changes, and redirect rejection. SQLite checks cover owner management, credential redaction, activity filtering, grant deletion, settings rendering, and policy revision invalidation. The build, focused Go suites, SQLite integration, Swagger generation, Go lint, and template lint passed. The end-to-end pilot remains pending. The Gitea checkout does not include the runner sources, and the pinned protocol cannot negotiate or deliver external secrets. No disposable real-provider credentials or pilot participants were available for the release checks.
