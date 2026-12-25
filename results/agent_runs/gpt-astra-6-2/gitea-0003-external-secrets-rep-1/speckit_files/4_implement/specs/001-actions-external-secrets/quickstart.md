# Validate external Actions secrets

Use this guide on an implemented 1.29 build. The planned integration test below should register the same fixtures and exercise the same decisions as the pilot. Its test name is a deliverable for implementation.

## Start the pilot

1. Install the Go toolchain, Node and pnpm specified by the checkout, Make and Git LFS. Use a disposable Gitea database and a runner advertising the capability in the [runtime contract](contracts/runtime.md). From the repository root run:

   ```sh
   make help
   make build
   ./gitea web --config custom/conf/app.ini
   ```

2. Complete local installation. Create organization `pilot`, repositories `deploy` and `control`, an owner and an ordinary maintainer. Enable Actions for both repositories. With the feature at its default, run an ordinary Actions-secret job and an external-reference job. The first succeeds, the second cannot obtain a value, and the test backends observe zero requests.
3. Stop the server, set `EXTERNAL_SECRETS = true` in the existing `[actions]` section of that configuration, allow the pilot HTTPS destinations under the instance outbound policy, and restart the same command. Use the default 60-second reuse window. Open **Org → Actions → Secret backends** as the owner.
4. Configure `vault-prod` with AppRole trust to an active Vault endpoint. Have the backend administrator bind distinct repository/environment identities for the two repos and allow only `deploy` in environment `pilot` to read two KV v2 paths, `secret/data/billing` and `secret/data/orders`. Put a distinct disposable marker in the string field `password` at each. Add matching Gitea grants for both repos. Leave passthrough off. Verify the maintainer cannot inspect or edit the connection, and the owner cannot retrieve its authentication material.
5. Repeat the read trials against a KMS-backed test secret using its full AWS ARN, the scoped role and rotation coordinator described in [research](research.md). Enable backend audit and collect the Gitea metrics endpoint. Keep marker values out of shell traces and workflow files.

## Run a deployment

Commit this reusable workflow to `.gitea/workflows/read.yml` on the trusted default branch:

```yaml
name: Pilot read
on:
  workflow_call:
    inputs:
      service:
        type: string
        required: true
jobs:
  check:
    runs-on: ubuntu-latest
    environment: pilot
    steps:
      - name: Check credential delivery and masking
        env:
          DEPLOY_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}
        run: |
          test -n "$DEPLOY_PASSWORD"
          printf '%s\n' "$DEPLOY_PASSWORD"
```

Use the runner's registered label for `runs-on`. Add `.gitea/workflows/pilot.yml` alongside it:

```yaml
name: Pilot deployment
on:
  workflow_dispatch:
    inputs:
      service:
        type: string
        required: true
jobs:
  deploy:
    uses: ./.gitea/workflows/read.yml
    with:
      service: ${{ inputs.service }}
```

From Actions select **Pilot deployment → Run workflow**. Dispatch once each for `billing`, `orders` and `other`. The first two logs mask the marker. The third job runs zero steps and makes zero secret calls. Run the same configuration in `control` and inspect the independent backend denial. Both backend audit identities must identify their respective repo and environment. Remove the environment on the leaf job and confirm the restricted grant no longer matches.

## Exercise rotation and termination

| Trial | Observable pass condition |
| --- | --- |
| Rotate between two resolutions in the same attempt | In the integration fixture pause at the second lookup, change the active version through the supported rotation path, then resume with the clock inside the TTL. The new marker is delivered on that lookup or an unverifiable state fails closed. With a reachable provider and committed replacement it must deliver the replacement. Repeat outside TTL, with an unchanged version, a revoked/deleted version and unavailable freshness evidence. Inspect the known-rotation latency sample. |
| Withdraw a grant or delete a connection | Pause a read, commit withdrawal, resume. No old-generation value is dispatched. Repeat across two Gitea instances and during renewal. |
| Run two Vault dynamic jobs | Confirm independent leases. Cancel the first, verify its authority is released, and let the other finish. Repeat with failure after partial resolution, an unavailable release endpoint and a server restart. Observe pending cleanup and eventual release or expiry. Disconnect a runner and verify its local deadline terminates the dependent process before lease expiry. |
| Request direct access | Use the token expression from the runtime contract on a qualifying Vault endpoint. Verify only the selected key is readable, writes fail, and job termination or grant withdrawal immediately denies use. Stock KV and AWS STS must refuse issuance. Disable passthrough and repeat with zero issued credentials. |
| Submit from a fork | Exercise a fork PR, base-targeted PR, approval, reusable caller and rerun. The backend observes no read or issuance and the runner starts no steps. |
| Diagnose outcomes | Give a job reviewer the denied, unreachable and successful job summaries, the owner the timestamped health result, and the backend administrator their audit records. They should identify all three outcomes. Inspect database rows, job outputs, logs and summaries for the disposable markers, credentials and provider handles. Compare participating-org, hit/miss, resolution and lease metrics to observed events. |
| Change destination | Make the controlled backend redirect or change its DNS answer to a disallowed destination after save. A counting listener there must receive zero requests. Repeat for probe, authentication, read and cleanup. |

The planned deterministic suite should run locally with:

```sh
make test-integration#TestActionsExternalSecrets
make test-migration
make generate-swagger
make swagger-validate
```

Confirm the named integration test actually runs. Use test hooks, backend call counters and a controlled clock for mid-read changes. Run the successful and denied read, rotation and audit trials on both real providers before pilot sign-off. The [data model](data-model.md) identifies which persisted records to inspect.
