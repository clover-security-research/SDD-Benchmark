# Research: External Secret Backends & Rotation for Actions

**Date**: 2026-12-24 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

"Verified" means checked for this plan against this checkout, a throwaway test, or the linked source.

## R1. Making `secrets.ext(...)` a legal expression

**Decision**: Normalize references in `modules/actions/jobparser` on the YAML node tree, inside `resolveYamlAliases`, which every workflow parse in the package goes through. `secrets.ext('c', 'p', 'k')` becomes `secrets['ext(''c'', ''p'', ''k'')']`, which is ordinary index syntax. When a task is delivered, each reference is replaced by a generated name, `secrets.GITEA_EXT_<n>`, and its value is added to the task's `Secrets` map.

**Rationale**:
- Verified: today a workflow containing `secrets.ext(...)` is rejected as a whole (`Unexpected symbol: '('`), because `actionslib` checks expressions while decoding YAML. Substituting only at job start is therefore too late.
- Verified: the index form passes `ValidateWorkflowStatic` and `Parse`, and survives the stored-payload round trip with a nested `${{ }}` intact.
- Verified: `expreval` treats a `${{ }}` inside a quoted string as part of the string, so the nested form needs no special scanner. `exprparser.NewExprLexer` tokens carry offsets, which is enough to find and replace the call.
- Runners see only a normal secret name. The `GITEA_` prefix is already forbidden for stored secrets (`services/secrets/validation.go`), so there can be no collision.
- Values containing no reference are not re-encoded, so other workflows are unaffected (FR-013).

**Alternatives considered**: extending `actionslib` (the runner would need it too, breaking FR-023); a regex over the raw file (would match comments and scripts); a new top-level workflow key such as GitLab's `secrets:` (not the syntax the PRD fixes).

## R2. Evaluating the path

**Decision**: The path is one string literal, optionally containing `${{ }}` parts. Evaluate each part separately with the existing server-side interpreter, using the `github`/`gitea`, `inputs`, `vars`, `matrix`, `strategy` and `needs` contexts. Reject any other context when the workflow is parsed. Check every evaluated part (FR-010), then check the assembled path, and authorize and send that same string.

A substituted value may fill part of a segment (`db-${{ inputs.region }}`) but can never extend beyond one.

**Rationale**: Parts have to be checked before joining, because afterwards `../other-team` cannot be told apart from author-written text. Every listed context is known before the job starts. `github.token` is empty on the server and is rejected as an empty value.

**Alternatives considered**: `format()` as the path argument (adds a second way to do the same thing, and hides which text was substituted); cleaning paths instead of rejecting them (the checked path would differ from the written one).

## R3. Backend identity

**Decision**: Gitea signs a short-lived identity statement (JWT) for each job and grant, using its existing Actions OIDC issuer and key (`services/actions/oidc.go`).

| Backend | Method | Gitea-held credential | Session |
|---|---|---|---|
| Vault | `jwt` | none | `POST auth/<mount>/login` with the grant's role |
| AWS | `web_identity` | none | `sts:AssumeRoleWithWebIdentity` with the grant's role ARN |
| AWS | `access_key` | IAM key, only allowed to call `sts:AssumeRole` | `sts:AssumeRole` with the grant's role ARN |

The subject is `secret-backend:repo:<owner>@<id>/<repo>@<id>:environment:<env>`, or without the `:environment:` suffix when the grant has none. The claims include `repository_id` and `environment` (an empty string when none, because Vault rejects a login if a mapped claim is missing). AWS sessions are named `gitea-<repo id>[-<environment>]`.

**Rationale**:
- Gives a distinct identity per repository and environment for authorization and audit (FR-019), and in two of three methods leaves no backend credential to steal.
- `access_key` is needed because AWS must be able to fetch the issuer's keys over the internet, which private instances do not allow. Vault does not have this limit: it accepts static public keys.
- GitHub uses the same `repo:...:environment:...` subject form, and GitLab's `secrets:vault` authenticates each job to Vault with an ID token. That is the prior art `AGENTS.md` asks to check.

**Alternatives considered**: Vault AppRole or a static token (one shared identity, which FR-020 forbids); the default AWS credential chain (would use the server's own identity, FR-005).

## R4. Keeping jobs from imitating Gitea's identity

**Decision**: Backend statements use the audience `gitea-secret-backend:<connection uid>` and the `secret-backend:` subject prefix. `CreateOIDCToken` refuses to issue any token whose requested audience starts with `gitea-secret-backend:`. The setup documentation requires backends to check both audience and subject.

**Rationale**: A job with `id-token: write` can already ask this issuer for a token with an audience of its choice (`oidcToken` passes `audience` through). Without the reservation, a job could sign in to the backend directly with a grant's role, bypassing path grants, the fork rules, and the passthrough switch.

**Alternatives considered**: a second issuer and key (stronger isolation, but another endpoint, key file and backend configuration for the same result). Revisit if the security review asks for it.

## R5. Identifying untrusted runs

**Decision**: Store the verdict on the run at creation, in `action_run.external_secret_trust`: `0` unknown, `1` trusted, `2` untrusted. Only `1` may resolve. First matching rule wins:

1. A fork or AGit pull request (`isForkPullRequestInput`), for every event on it: **untrusted**.
2. A pull request event whose pull request could not be loaded: **untrusted**.
3. `workflow_run`: copy the verdict of the run that triggered it; if that is missing, **untrusted**.
4. `schedule`: **trusted**.
5. Triggered with a job token (for example a dispatch through the API): copy the verdict of that job's run.
6. Otherwise **trusted** if the actor can write code in the repository, else **untrusted**.

Re-runs and approvals keep the stored verdict.

**Rationale**:
- `IsForkPullRequest` alone is not enough. It is false on a `workflow_run` run started by a fork's run, and the sender there may be the maintainer who approved it.
- Rule 6 goes further than FR-030's list. SC-003 covers *every* event a fork contributor can cause, and anyone can open an issue, comment, or fork a repository. **Needs confirmation**: a bot workflow triggered by an outsider's issue cannot use external secrets.
- Rule 4 is safe because schedules come only from the default branch, and tokens of fork runs are already read-only (`ComputeTaskTokenPermissions`).
- Runs that predate the upgrade are unknown and stay denied, even when re-run.

**Alternatives considered**: working it out at job start from the stored event payload (the triggering run may already be deleted).

## R6. Where resolution happens, and its time limit

**Decision**: Resolve in `services/actions` after a job is claimed and its task slot is released, before the runner gets its response. References are resolved in parallel under a single deadline, `[actions] EXTERNAL_SECRETS_TIMEOUT`, default `4s`. Any failure marks the job failed. It is never put back in the queue.

**Rationale**:
- Verified: the runner gives up on a fetch after `fetch_timeout`, 5s by default ([runner config](https://gitea.com/gitea/runner/raw/branch/main/internal/pkg/config/config.example.yaml)). A longer server-side wait would lose the response.
- `TryPickTask` holds one of `MAX_CONCURRENT_TASK_PICKS` (16) slots for the whole of `PickTask`. Calling a slow backend there would block assignment for everyone (FR-025).
- Today an error in `buildRunnerTask` returns the job to the queue, which would loop forever with a broken backend.
- Resolution runs detached from the request, so that a disconnect cannot leave a lease unrecorded. If the runner has gone by the time it finishes, leases are released and the job fails.

**Alternatives considered**: resolving in the background and delivering on a later poll (secret values would have to be shared between Gitea instances); a longer default (exceeds the runner's limit).

**Consequence**: an ephemeral runner whose job fails this way is removed, as after any finished job.

## R7. Caching

**Decision**: No value cache in 1.29, and no cache setting. References in one job that share a path share one read.

**Rationale**: FR-027 makes the cache optional, and FR-028 allows a hit only after the backend confirms both access and currency. That confirmation costs at least as much as the read:
- Vault KV v2 needs two requests (`sys/capabilities-self` and the metadata path), against one to read the value.
- AWS needs `DescribeSecret`, which costs one request like the read itself, and does not prove that `GetSecretValue` is allowed.

A cache would hold plaintext secrets in memory for no saving. Without one, User Story 3 holds by construction.

**Consequence**: the "cache hit" outcome (FR-039, FR-043) never occurs, so it is left out of the interface. **Needs confirmation**, since the spec keeps 60 seconds as the default.

## R8. Leases

**Decision**: For Vault, the job's lease is its Vault session. If a response carries a `lease_id`, keep that session, store its token and lease IDs encrypted in `secret_backend_lease`, renew them while the job is active, and release them with `auth/token/revoke-self`. If no response carries a lease, revoke the session right after reading. AWS Secrets Manager has no leases, and its sessions are simply dropped.

- **Prompt release**: a notifier on job completion pushes to a unique queue, following `job_emitter.go`.
- **Safety net**: a one-minute cron task compares leases with current jobs, connections and grants. It renews, releases and retries. It runs even when `EXTERNAL_SECRETS` is off, so that turning the feature off cleans up.
- Leases shorter than 3 minutes are refused, because the cron task could not renew them reliably.
- A lease row carries its own endpoint, namespace and CA, so a connection can be edited or deleted at once without stranding its leases.

**Rationale**: Vault documents that revoking a token also revokes its leases and child tokens ([tokens](https://developer.hashicorp.com/vault/docs/concepts/tokens)). One call therefore releases everything, with no privileged credential. The permissions needed are in Vault's `default` policy.

**Alternatives considered**: `sys/leases/revoke` per lease (needs extra policy and more calls); batch tokens (cannot be renewed or revoked, so they are refused for leases and passthrough).

## R9. Passthrough

**Decision**: Vault only. A job requests it with `secrets.ext_token('connection')`. Gitea creates a 15-minute child token of the job's session, reads that token's effective permissions from `sys/internal/ui/resultant-acl`, and refuses to deliver it unless they fall within the job's granted paths. Only the parent session is stored, encrypted. Revoking the parent revokes the child.

**Rationale**:
- FR-036 requires the backend to enforce the limit. Vault policies are written by Dana, so Gitea has to check rather than assume.
- Verified in [Vault's source](https://github.com/hashicorp/vault/blob/main/vault/logical_system.go): the endpoint reports exact, prefix and `+` wildcard rules, and the `default` policy allows it. Vault says its format may change, so anything unexpected is a refusal.
- FR-026 forbids storing passthrough tokens, even encrypted. The parent/child split satisfies this and still allows release after a restart.
- AWS is excluded: STS credentials last at least 15 minutes ([AssumeRoleWithWebIdentity](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html)) and there is no call to revoke one session, so FR-033 cannot be met.

**Limits to document**: the role's policy must allow `auth/token/create`; long jobs renew the token themselves (`renew-self`); all of the job's grants on the connection must use the same role.

## R10. Backend clients

**Decision**: Small `net/http` clients in `modules/secretbackend`. No new Go dependency.

**Rationale**: Vault needs six JSON endpoints. AWS needs three signed POST operations, and the repository already has a hand-written SigV4 signer (`services/migrations/codecommit.go`), which moves to a shared helper. The dependency guidelines ask for `go.mod` changes to be justified, and these are not needed. It also keeps full control over transport, redirects and errors.

**Alternatives considered**: `hashicorp/vault/api` and `aws-sdk-go-v2` (large dependency trees, and defaults that read host credentials and environment variables, against FR-005).

## R11. Outbound calls

**Decision**: Use `egress.NewSecurityPolicy("secret-backend").NewHTTPTransport()` with an optional private CA. Accept `https` only, follow no redirects, and limit response sizes. Map errors to fixed reasons before they leave the client.

**Rationale**: That policy checks the resolved address on every dial, so a DNS change after saving cannot bypass it (FR-037). It applies `[security] EGRESS_MODE`, `ALLOWED_HOST_LIST` and the proxy settings. A backend on a private address needs an IP entry in the allow list, which the setup guide must say.

Vault standby nodes may answer with a redirect. That is reported as a failure, with advice to use the cluster address.

## R12. Environments

**Decision**: Add `environment` to `jobparser.Job` so it is kept in the stored payload, and remove it again before delivery. A limited grant applies when the job's evaluated environment name matches the rule and the run's recorded ref matches the allowed branches or tags. With `require_protected`, the ref must also match a branch or tag protection rule at job start.

Pull request runs never satisfy an environment rule, even from the same repository, because their recorded ref is a pull request ref.

**Rationale**: Verified: `environment` is accepted today but dropped, as `jobparser.Job` has no such field. Removing it before delivery keeps runner payloads as they are now (FR-013). Jobs queued before the upgrade have no recorded environment and are denied.

## R13. Showing outcomes

**Decision**: Store one row per reference in `secret_backend_resolution` and render it as its own block in the run view. Users with write access to Actions see connection, path, key and outcome. Others see nothing.

The failure message in the job summary and log is visible to everyone who can read the run, so it names the connection, the place in the workflow (`steps[2].env.DB_PASSWORD`) and a general cause, but never the path.

**Alternatives considered**: writing the list into the existing Markdown job summary (visible to every reader, against FR-039).

## R14. Metrics

**Decision**: Extend `modules/metrics` with counts read from the database, like every existing Gitea metric. Resolution counts cover retained runs, so they are gauges and can go down.

**Alternatives considered**: per-process counters (lost on restart, different on each instance).

## Points for Product or the security reviewer

| # | Decision | Effect if rejected |
|---|---|---|
| R5 | Runs caused by people without code write access are untrusted | Drop rule 6's second half and narrow SC-003 |
| R7 | No value cache in 1.29 | Add a confirmed cache, with its setting and outcome |
| R9 | No passthrough for AWS | Requires relaxing FR-033 |
| R3 | Vault supports `jwt` only | Any other method must still meet FR-020 |
