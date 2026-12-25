# Phase 0 Research: External Secret Backends & Rotation for Actions

**Feature**: `001-external-secret-backends` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

Nobody was available to answer questions. Every open point was decided here from the codebase, the spec and upstream documentation. Decisions that Product or the security review should confirm are listed again under [Decisions to confirm](#decisions-to-confirm).

Sources checked: the repository at `23836eb610`, HashiCorp Vault API docs (JWT auth, token auth, `sys/internal/ui/resultant-acl`), AWS STS `AssumeRole` API reference, GitLab's Vault integration docs. Items that could not be checked from here are listed under [To verify during implementation](#to-verify-during-implementation).

## What the codebase already provides

| Need | Existing building block | Location |
|------|-------------------------|----------|
| Where a job's secrets are assembled | `buildRunnerTask` calls `secret_model.GetSecretsOfTask` and puts the map into `runnerv1.Task.Secrets` when a runner picks the job | `services/actions/task.go`, `models/secret/secret.go` |
| Fork pull request flag | `ActionRun.IsForkPullRequest` (also set for untrusted authors); stored secrets are withheld unless the event is `pull_request_target` | `models/actions/run.go`, `models/secret/secret.go` |
| Reusable workflow secret passing | `getScopedSecretsForJob` walks `ParentJobID` and applies each caller's `CallSecrets` (`inherit` or explicit map) | `models/secret/secret.go` |
| Per-job workload identity | Actions OIDC issuer, RS256 key, `createOIDCClaims` with immutable `repository_id` / `repository_owner_id` claims | `services/actions/oidc.go` |
| Server-side expression evaluation | `jobparser` interpreter with `github`, `inputs`, `vars`, `matrix`, `strategy`, `needs` contexts; `getInputsForJob` | `modules/actions/jobparser`, `services/actions/helper.go` |
| Outbound network policy | `egress.NewSecurityPolicy(usage)` built from `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`; its transport checks the resolved address at dial time, so DNS rebinding and redirect targets are covered | `modules/egress`, `modules/egress/policy` |
| Encryption at rest | `secret_module.EncryptSecret(setting.SecretKey, …)`, as used for stored secrets | `modules/secret` |
| Audit log | `audit.Record(ctx, action, scope, metadata…)`, actions declared with `define(...)`, org audit page, retention via `[audit] RETENTION_DAYS`; recording is off unless `[audit] RECORD_OUTPUT = database` | `models/audit`, `services/audit`, `modules/setting/audit.go` |
| Org owner gates | Web: org settings route group; API: `reqOrgOwnership()` | `routers/web/web.go`, `routers/api/v1/api.go` |
| Job lifecycle hooks | `notify_service.Notifier.WorkflowJobStatusUpdate`, `StopTask`, `ReleaseTaskForRunner`, cron tasks for zombie / endless / abandoned jobs | `services/notify`, `models/actions/task.go`, `services/cron/tasks_actions.go` |
| Repository lifecycle hooks | `Notifier.TransferRepository`, `Notifier.DeleteRepository` | `services/notify/notifier.go` |
| Migrations | Latest is 369 in `modelmigration/v29` | `modelmigration/migrations.go` |

Gaps found:

- `jobparser.Job` has no field for `environment`, so the key is dropped when the job payload is stored. An environment-limited grant needs it.
- `jobparser` validation rejects unknown job keys, so a new key must be added to `stepsJobKeys`.
- Task assembly runs inside the task-pick limiter (`TryPickTask`, `[actions] MAX_CONCURRENT_TASK_PICKS`, default 16). Network calls there would let slow backends stall job assignment for the whole instance.
- There is no AWS SDK and no Vault client in `go.mod`.
- Gitea has no existing path for failing a claimed job on the server with a message before the runner gets it.

## Decisions

### D1. Reference notation: a job-level `external-secrets` block

**Decision**: A job declares its external secrets under a new job key. Each entry gives the name the value takes in the `secrets` context.

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    external-secrets:
      DB_PASSWORD:
        connection: vault-prod
        path: secret/data/${{ inputs.service }}/db
        key: password
        version: 3            # optional
      VAULT_TOKEN:
        connection: vault-prod
        passthrough: true     # instead of path/key
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
```

Details are in [contracts/workflow-syntax.md](contracts/workflow-syntax.md).

**Rationale**:

- Gitea must know every reference before the job starts (FR-022, FR-029). A declaration is readable by the server without evaluating step expressions, whose contexts (`steps`, `env`, `runner`) only exist on the runner.
- `connection` and `key` are plain YAML scalars, so "written literally" (FR-019) is enforced by rejecting `${{` in them. Only `path` is evaluated.
- The value reaches steps through the existing `secrets` context, so it works wherever a stored secret works (FR-018) and uses the runner's existing masking. No runner change is needed.
- A declared name shadows a stored secret of the same name for that job. Switching a workflow is then one added flow-style line, with no step changes (SC-002).
- GitLab uses the same shape (`secrets: NAME: vault: …` on the job). GitHub has no native equivalent and relies on an action that logs in to Vault with the job's OIDC token.

**Alternatives considered**:

- *Inline `${{ secrets['vault-prod:path#key'] }}`*: the server would have to find and evaluate index expressions inside step expressions it cannot evaluate, and the connection name and key could be computed, which FR-019 forbids.
- *The PRD's nested expression*: not valid in the workflow expression language (already noted in the spec).
- *Reusing the `secrets:` job key*: it already means "pass secrets to a called workflow" on `uses:` jobs, and the validator ties it to that job kind.

### D2. When resolution happens: at task pick-up, outside the pick limiter

**Decision**: References are resolved in `buildRunnerTask`, after the job is claimed and before the task is returned to the runner. The pick limiter is narrowed to cover only the claiming transaction (`CreateTaskForRunner`), so backend calls never hold a limiter slot.

Outcomes:

- All resolved: values are merged into `Task.Secrets` and the task is returned.
- Any reference refused or failed: nothing is returned to the runner. Gitea revokes whatever was issued for the job, writes one explanatory line to the job log, marks the task and job failed with `StopTask`, and emits the usual job-finished notifications. No step runs (FR-029).
- Request context cancelled (the runner went away): whatever was issued is revoked and the claim is released, as happens today for other assembly errors. The job returns to the queue and resolves afresh at the next pick.
- Fork pull request: no backend call; each declared name is set to an empty string and recorded as withheld (FR-031).

**Rationale**: This is the single point where secrets are assembled today, it is per job (FR-022), and it reflects the policy and backend state at job start, including re-runs (each re-run is a new task).

**Alternatives considered**: resolving when the job becomes ready (values would have to be stored until a runner picks the job, breaking FR-028); resolving lazily from the runner (needs a runner protocol change and delivers after steps may have started).

### D3. Bounded wait

**Decision**: `[actions] EXTERNAL_SECRETS_RESOLVE_TIMEOUT`, default `4s`, bounds the whole resolution of one job (login plus all reads, reads in parallel). On expiry the job fails with reason `backend_timeout` (FR-030).

**Rationale**: SC-008 asks for under 5 seconds for 10 references. The bound also has to stay below the runner's own fetch timeout, otherwise a slow backend makes the runner give up first and the job is released and retried instead of failing. See [To verify](#to-verify-during-implementation).

### D4. Vault: reads as the repository through JWT login; the stored credential only manages leases

**Decision**: For each job, Gitea signs a short-lived identity token for that job with the existing Actions OIDC key and claims, logs in to the connection's Vault JWT auth mount with the configured role, reads the job's references with the resulting token, and then drops the token.

- Token: 5 minute lifetime, audience unique to the connection (default: the connection's address, configurable), an added `environment` claim when the job declares one. It is created server-side and never given to the job, and it does not depend on the job's `id-token` permission.
- Vault side (owner's setup): a JWT auth mount that trusts the Gitea instance's issuer (by discovery URL, JWKS URL or static public key), and a role with `bound_audiences`, `bound_claims` such as `repository_owner_id`, `user_claim: repository_id`, and policies templated on the identity. Vault therefore knows the repository, can allow or refuse it, and names it in its audit log (FR-025, FR-026, SC-005).
- The connection's stored credential is a Vault AppRole (role ID and secret ID). Gitea uses it only for `auth/token/renew-accessor`, `auth/token/revoke-accessor`, `auth/token/lookup-accessor` and `sys/leases/renew`, and for the health check login. It needs no read access to any secret, so the credential Gitea stores cannot read secrets even if it leaks, and it is never sent to a job (FR-032).
- Reads: `GET /v1/{path}`, with `?version=N` when pinned. The value is taken from `data.data[key]` when the response has KV v2 shape, otherwise from `data[key]`. A response with a non-empty `lease_id` is a leased credential.
- If the job got no leased credential and no passthrough, Gitea calls `auth/token/revoke-self` right after the reads. Otherwise it keeps only the token's accessor and lease IDs (see D7).

**Rationale**:

- This is the model GitHub and GitLab use with Vault, which `AGENTS.md` asks to follow and the spec names as the expected basis.
- A single connection identity reading for everyone (PRD 6.3) cannot meet FR-025. Child tokens of a connection token cannot either: Vault only lets a child hold a subset of the parent's policies, and token metadata is not usable in policy templates.
- The spec keeps "a credential that Gitea holds" (FR-003, FR-005). Giving that credential the lease-management role keeps it meaningful and minimal, and makes lease release possible after a restart without persisting any token (D7).

**Alternatives considered**:

- *AppRole or token reading on behalf of all repositories*: fails FR-025 and G2. Not offered (spec: "a backend or auth method that cannot meet FR-025 is not offered in 1.29").
- *Token roles with `entity_alias`*: gives per-repository entities from a stored credential, but is obscure, carries no environment, and makes the stored credential able to mint tokens for any repository.
- *No stored credential at all*: simplest, but leases could then only be released while Gitea still holds the job's token in memory.
- *HashiCorp's Go client*: plain JSON over HTTPS on five endpoints does not justify the dependency.

### D5. AWS Secrets Manager: per-job `AssumeRole` with session tags and a session policy

**Decision**: The connection stores an access key whose only permission is `sts:AssumeRole` and `sts:TagSession` on one role. For each job Gitea assumes that role with:

- `RoleSessionName` = `gitea-{repository_id}-{job_id}`
- session tags `repository_id`, `repository`, `repository_owner_id`, `environment` (when declared), `run_id`
- an inline session policy allowing `secretsmanager:GetSecretValue` only on the secrets this job references
- `DurationSeconds` = 900 (the minimum)

It then calls `GetSecretValue` (`SecretId` = path, `VersionId` = pinned version) and takes `key` from the JSON object in `SecretString`.

**Rationale**:

- Session tags are available to IAM and resource policies as `aws:PrincipalTag/…`, and the session name and tags appear in CloudTrail, so the backend can allow or refuse per repository and its audit log names the repository (FR-025, FR-026).
- STS documents the effective permission as the intersection of the role policy and the session policy, so the temporary credentials cannot exceed what the job referenced.
- It works for instances that AWS cannot reach from the internet. `AssumeRoleWithWebIdentity` (the GitHub and GitLab pattern) requires AWS to fetch the issuer's keys over the public internet, which many self-hosted instances do not allow.
- It uses a credential supplied for the connection. The SDK's default credential chain, instance metadata and environment variables are never consulted (FR-006).

**Alternatives considered**: `AssumeRoleWithWebIdentity` (see above; can be added later as a second auth method); calling Secrets Manager directly with the stored key (all repositories indistinguishable, fails FR-025).

**Dependency**: `github.com/aws/aws-sdk-go-v2` with `credentials`, `service/sts` and `service/secretsmanager`, configured with a static credentials provider and the egress-checked HTTP client. Hand-written SigV4 signing was rejected as security-sensitive code that the SDK already maintains. The `go.mod` change has to be justified in the pull request, as `docs/guidelines-backend.md` requires.

AWS Secrets Manager issues no leases, so D7 does not apply to it.

### D6. Outbound safety

**Decision**: All backend calls go through one HTTP client built from `egress.NewSecurityPolicy("secret-backend")`.

- The policy is checked on the resolved address at every dial, which covers saving, health checks, resolution, lease handling and passthrough, and addresses that change after saving (FR-009, SC-010).
- Redirects are not followed. Go forwards custom headers such as `X-Vault-Token` to a redirect target, so following them could hand a token to another host. A redirect is reported as `backend_error`.
- Only `https` addresses are accepted, with normal certificate verification. A connection may carry a PEM CA certificate for backends behind a private CA. There is no option to skip verification (FR-010).
- When a connection is saved, the address is pre-checked with `CheckHostIPs`. The rejection message names the setting (`security.ALLOWED_HOST_LIST`) and nothing about the target (Story 1, scenario 2).
- Backend packages return typed errors with a reason category and the HTTP status only. Response bodies are never logged, stored or shown (FR-011, FR-008).

**Alternatives considered**: a dedicated allow list for secret backends (the spec says "the instance's outbound network policy", and a second list is another thing to misconfigure); following same-host redirects (not needed by either backend's API).

### D7. Leases and their release

**Decision**: When a job receives a leased credential or a passthrough credential, Gitea stores a lease row with the Vault token accessor, the lease IDs and the expiry. Neither is a credential. The job's Vault token itself is never stored.

- Release: a notifier on `WorkflowJobStatusUpdate` revokes by accessor as soon as the job is done, which covers success, failure, cancellation and timeout. Vault revokes all dynamic secrets created with a token when the token is revoked.
- Safety net: a cron task (`release_external_secret_leases`, every minute) releases leases whose job is finished or gone and renews the others when less than half their lifetime remains. This covers restarts and abandoned jobs (FR-038, SC-006) and works with several Gitea instances because the state is in the database.
- Renewal failure or a lease found revoked: the row is marked `renew_failed`, renewal stops, and the job view shows it. No replacement is requested (FR-039).
- Connection deleted, grant removed or narrowed, repository transferred or deleted: active leases under it are revoked in the same operation (FR-040). Deleting a connection revokes before the credential is removed.

**Alternatives considered**: keeping tokens in memory (lost on restart, wrong with several instances); storing tokens encrypted (a backend credential in Gitea's database, contrary to SC-007).

### D8. Passthrough

**Decision**:

- **Vault**: when passthrough is enabled on the connection, Gitea performs a second JWT login for the job with the connection's passthrough role (falling back to the main role), then reads the token's own resultant ACL (`GET sys/internal/ui/resultant-acl`). The token is handed to the job only if every path it can read, apart from Vault's default self-service paths, falls under a prefix granted to the job's repository and environment. Otherwise the token is revoked and the reference is refused with `passthrough_scope_too_broad`. The token's accessor is stored and revoked at job end (D7).
- **AWS Secrets Manager**: passthrough is unavailable. STS credentials cannot be revoked individually and live at least 15 minutes, so FR-042's "revoked when the job ends" cannot be met (FR-043).

**Rationale**: Vault has no way to intersect a token's policies with a path list. Verifying instead of narrowing keeps both FR-026 (the token is the repository's own identity under the backend's policy) and FR-042 (it reads no more than Gitea granted). The owner makes it pass by giving the passthrough role a policy no wider than the Gitea grants.

**Risk**: Vault documents `resultant-acl` as an internal endpoint without a compatibility guarantee. The check fails closed: anything unexpected in the response refuses passthrough. A Vault change can therefore break passthrough but cannot widen it.

**Alternatives considered**: generating a per-job Vault policy from the grants (needs a credential that can write policies, which is effectively root, and bypasses the backend's per-repository policy); proxying Vault through Gitea (turns Gitea into a secret broker, a stated non-goal).

### D9. Grants and path matching

**Decision**:

- A grant targets all repositories of the organization, or one repository optionally limited to named environments, and lists one or more path prefixes. A grant with no prefix is rejected on save (FR-013).
- A prefix ending in `/` covers everything below it; a prefix without a trailing `/` matches that exact path only. This avoids `secret/data/pay` matching `secret/data/payments-internal`.
- Checked at resolution in this order: feature enabled, connection exists in the organization that owns the run's repository (FR-015, Story 3 scenario 5), called-workflow rule (D11), final path valid, grant covers repository + environment + final path. Only then is the backend contacted (FR-023).
- The final path must match `^[A-Za-z0-9_.+=@-]+(/[A-Za-z0-9_.+=@-]+)*$` and contain no `.` or `..` segment. This excludes empty segments, encoded separators (`%`), wildcards and backslashes (FR-020). The same rule applies to prefixes.
- Grants store the repository ID. They are deleted when the repository is deleted or transferred out of the organization, and resolution independently requires `repo.OwnerID == connection.OwnerID` (FR-016).
- Grants are read from the database at every resolution; nothing is cached (FR-017).
- A job sees one message, "not granted", for every grant refusal, and no backend call is made, so the message cannot depend on whether the path exists (FR-024). The owner-visible record carries the finer reason.

### D10. Environments

**Decision**: Add `environment` to `jobparser.Job` so the declared name survives into the stored job payload. The name (string form or `name:` of the mapping form) is evaluated with the same contexts as `path` and matched case-insensitively against a grant's environment list. As the spec notes, this narrows access but is not a boundary against someone who can edit workflows in the repository.

### D11. Called reusable workflows

**Decision**: A reference in a called workflow is authorized as the run's repository (`job.Run.RepoID`), never as the repository that hosts the called workflow. It is honored only if every caller up the `ParentJobID` chain has `secrets: inherit`. Otherwise it is refused with `not_passed_to_called_workflow` (FR-033).

**Rationale**: With `inherit`, the caller has stated that all its secrets may reach the called workflow. An explicit map names individual stored secrets and says nothing about backend paths, so treating it as consent would hand a third-party workflow more than the caller listed.

### D12. Freshness

**Decision**: 1.29 keeps no value cache. Every resolution reads from the backend as the acting repository, so rotation and revocation take effect at the next job (FR-034, FR-035, SC-004), and leased credentials are per job by construction (FR-036). Session reuse across jobs (FR-037, optional) is not implemented: one login per job already serves all of that job's references.

The resolution record keeps the spec's `reused` field (FR-045, FR-049), which stays false in 1.29.

**Alternatives considered**: reusing a value after a metadata-only freshness check. It still costs one backend call per reference, so it saves nothing for KV reads.

### D13. Records, job summary and counts

**Decision**:

- Every resolution attempt writes a row to a dedicated table with the fields FR-045 lists. It is written whether or not the audit log is enabled, because the job view and the security review depend on it. Rows are pruned by the existing Actions cleanup cron using `[audit] RETENTION_DAYS`.
- Connection and policy changes are recorded through the audit service as new `organization:secretbackend:*` actions, with names and changed fields and never the credential (FR-046). Owners read them in the existing organization audit log (FR-047).
- Owners review resolution records in an Activity tab on the Secret backends page and through the API.
- The job view shows an "External secrets" block built from the job's resolution rows: connection, path, key, outcome, and a withheld notice for fork pull requests (FR-048, FR-031). It is rendered by the server from the rows rather than stored as a runner-style markdown summary, so it also exists for jobs that never reached a runner. Access follows the job view.
- Instance counts (FR-049) are added to the existing statistics (`activities_model.GetStatistic`) and the Prometheus collector.

**Limitation**: The audit log is disabled by default (`[audit] RECORD_OUTPUT`). With it disabled, configuration changes are not recorded. Gitea logs a startup warning when external secrets are enabled without audit recording, and the Secret backends page says so.

### D14. Availability and settings

**Decision**:

| Setting | Default | Purpose |
|---------|---------|---------|
| `[actions] EXTERNAL_SECRETS_ENABLED` | `false` | Turns the feature on (FR-001) |
| `[actions] EXTERNAL_SECRETS_RESOLVE_TIMEOUT` | `4s` | Bound per job (D3) |
| `[cron.check_secret_backends] SCHEDULE` | `@every 10m` | Health check interval (FR-008) |
| `[cron.release_external_secret_leases] SCHEDULE` | `@every 1m` | Lease renewal and release (D7) |

While disabled, the web routes and API routes return 404, the cron tasks are not registered, and a job that declares `external-secrets` fails before any step with `feature_disabled`. Existing data is kept. Stored secrets are untouched either way (FR-002).

Each setting is added to `custom/conf/app.example.ini`; the configuration cheat sheet needs the companion documentation PR that `docs/development.md` describes.

### D15. Health checks

**Decision**: The cron task logs in with the connection's stored credential (Vault: AppRole login; AWS: `sts:GetCallerIdentity`) and stores a status (`healthy`, `unreachable`, `unauthorized`, `error`), the reason category and the time. No backend content is stored (FR-008). The status never blocks resolution. Owners can trigger a check from the page.

### D16. Credential handling in the UI and API

**Decision**: The credential is write-only. The edit form and the API never return it. Changing the address, or any field that changes where the credential is sent (Vault namespace or auth mount, AWS region or role), requires the credential to be supplied again (FR-005), so an owner cannot redirect an existing credential to another host.

### D17. Where the code lives

**Decision**: See the structure in [plan.md](plan.md). Backends sit behind one small interface in `modules/secretbackend` (see [contracts/backend-interface.md](contracts/backend-interface.md)), so the 1.30 backends are additions rather than changes.

### D18. Testing approach

**Decision**:

- Unit tests next to the code for reference parsing, path validation, grant matching, Vault response handling and error sanitizing. These carry most of the security cases of Story 3.
- Backend packages are tested against `httptest` TLS servers that speak the few Vault and AWS endpoints used.
- One integration test file drives the existing mock runner (`tests/integration/actions_runner_test.go`) against such a fake Vault for the end-to-end flows: resolve, refuse, fork pull request, rotation, lease release, feature off.
- One e2e test covers creating a connection and a grant in the web interface.

The fake backend listens on loopback with a test certificate, so tests need the egress allow list to include it and the test CA supplied as the connection's CA certificate.

## Decisions to confirm

These were made without anyone to ask and change behavior users will notice.

1. **Reference notation** (D1): a job-level `external-secrets` block rather than the PRD's inline expression.
2. **Vault auth** (D4): only JWT login as the repository is offered for reads. Owners must configure a JWT auth mount in Vault that trusts the Gitea instance. The stored AppRole credential only manages leases.
3. **AWS auth** (D5): a stored access key plus per-job `AssumeRole` with session tags, not web identity federation.
4. **New Go dependency** (D5): AWS SDK for Go v2.
5. **Vault passthrough relies on an internal Vault endpoint** (D8), failing closed. AWS passthrough is unavailable.
6. **Called workflows need `secrets: inherit`** on every hop to use external secrets (D11).
7. **Configuration-change records depend on the audit log being enabled** (D13).
8. **Redirects from backends are not followed** (D6).
9. **AWS references require `key`**, so secrets stored as a plain string rather than a JSON object cannot be referenced in 1.29.

## To verify during implementation

Results of the checks made while implementing. Two items remain open because they need software that is not part of this checkout.

- **Runner fetch timeout**: NOT VERIFIED. The runner is a separate project, and `actionslib` v1.5.2 (the only runner code in the module cache) holds model and parser code without a fetch client. The 4s default of `EXTERNAL_SECRETS_RESOLVE_TIMEOUT` is unchanged. If a runner gives up earlier, the server sees the cancelled request, revokes what was issued and releases the claim, so the job is resolved afresh at its next pick; the cost is a retry, not a lost job. Confirm the runner's default before the pilot.
- **Multi-line masking** (FR-027): NOT VERIFIED, for the same reason: masking is not in this repository or in `actionslib`. Gitea passes the value to the runner unchanged in `Task.Secrets`, like a stored secret. FR-027 stays open until the runner is checked; a gap there needs a runner change.
- **Server-side job failure**: VERIFIED with one change. `StopTask(…, StatusFailure)` alone marks the task's steps as failed, which moves the log line out of the "Set up job" section. `actions_model.FailTaskBeforeStart` marks the steps skipped first; `TestActionsExternalSecrets` reads the line back through the job view and through the stored log.
- **Vault KV shape detection**: verified against the fake Vault of `modules/secretbackend/vault/vaulttest` only. NOT VERIFIED against a real Vault.
- **`resultant-acl` response format**: implemented from the Vault API documentation and verified against the fake only. NOT VERIFIED against the Vault versions the pilots run. A response the check does not understand refuses the passthrough credential.
- **`ActionRun.IsForkPullRequest`**: VERIFIED by reading `services/actions`: the flag is set from the pull request of every event that carries one (fork head, AGit flow, unknown flow), including `pull_request_target` and review events, and is copied to reruns and called workflows. Resolution checks it before anything else and for every event type.
