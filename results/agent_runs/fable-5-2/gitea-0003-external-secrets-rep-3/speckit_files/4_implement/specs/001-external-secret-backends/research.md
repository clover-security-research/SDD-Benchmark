# Phase 0 Research: External Secret Backends & Rotation for Actions

Nobody was available for clarification, so every open point was decided here. Items marked
**VERIFY** rest on recollection of a third-party API and must be confirmed against the vendor's
documentation or a test instance before the code that depends on them is written.

## Findings in the codebase

| Area | What exists today | Where |
|------|-------------------|-------|
| Stored secrets delivery | `GetSecretsOfTask` builds a `map[string]string` that is sent to the runner in `runnerv1.Task.Secrets`; the runner evaluates `${{ secrets.* }}` and masks every value in that map | `models/secret/secret.go`, `services/actions/task.go` (`buildRunnerTask`) |
| Fork pull request rule | Stored secrets are withheld when `run.IsForkPullRequest && run.TriggerEvent != pull_request_target` | `models/secret/secret.go` |
| Per-job identity | Gitea is an OIDC issuer for Actions jobs (`/api/actions/oidc`, RS256, JWKS); `createOIDCClaims` produces `sub`, `repository_id`, `repository_owner_id`, `run_id`, `ref`, `event_name`, `job_workflow_ref` | `services/actions/oidc.go`, `routers/api/actions/oidc.go` |
| Outbound network policy | `egress.NewSecurityPolicy(usage)` gives an `http.Transport` whose dialer checks the address actually connected to (after DNS, on every dial, so also after redirects) against `[security] ALLOWED_HOST_LIST` / `EGRESS_MODE`; private, loopback and metadata addresses need an explicit IP allow entry | `modules/egress/policies.go`, `modules/egress/policy/policy.go` |
| Encryption at rest | `secret_module.EncryptSecret(setting.SecretKey, …)` | `modules/secret/secret.go` |
| Audit record | Typed actions declared with `define(...)`, recorded through `services/audit` with actor, scope and metadata; organizations have an audit log page | `models/audit/action.go`, `services/audit/` |
| Workflow parsing | Job keys are validated against a fixed list; the server already rewrites the job payload before sending it to the runner and evaluates expressions with server-known contexts | `modules/actions/jobparser/validate.go`, `services/actions/task.go` (`runnerWorkflowPayload`), `services/actions/context.go` |
| Reusable workflows | Expanded server-side into child jobs (`ParentJobID`); `job.Run.Repo` is always the repository the run executes in | `services/actions/reusable_workflow.go` |
| Task pick | Claim and payload assembly both run inside a per-process semaphore (`MAX_CONCURRENT_TASK_PICKS`); if payload assembly fails the claim is released | `services/actions/task.go` |
| Environments | `environment` is an accepted job key but nothing is stored or enforced | `modules/actions/jobparser/validate.go` |
| Runner protocol | `runnerv1` comes from the external module `gitea.dev/actionslib`; it cannot be changed from this repository | `go.mod` |
| Metrics | Prometheus collector fed from database counts | `modules/metrics/collector.go` |
| Constitution | `.specify/memory/constitution.md` is still the unfilled template | — |

## Decisions

### D1. How a workflow references an external secret

- **Decision**: A new job-level key `external-secrets` maps a secret name to a structured reference.
  The resolved value is added to that job's `secrets` context under the given name, so it is used
  as `${{ secrets.NAME }}` anywhere a stored secret can be used.

  ```yaml
  jobs:
    deploy:
      runs-on: ubuntu-latest
      external-secrets:
        DB_PASSWORD:
          connection: vault-prod
          path: secret/apps/${{ inputs.app }}/db
          key: password
          version: 3            # optional, latest when omitted
        VAULT_TOKEN:
          connection: vault-prod
          passthrough: true     # a short-lived backend token instead of a value
      steps:
        - run: ./deploy.sh
          env:
            DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
  ```

- **Rationale**:
  - The runner evaluates expressions and its protocol cannot be changed here. Anything placed in
    `Task.Secrets` is delivered and masked by every existing runner with the same rules as stored
    secrets (FR-020), so no runner release is needed.
  - Connection, path, key and version are separate YAML fields. Substituted text can never move a
    delimiter and turn part of a path into a key, version or connection name (FR-015, FR-016).
  - The server sees every reference before the job starts, which is what "fail before any step
    runs" (FR-019) and "no backend call for untrusted triggers" (FR-027) require.
  - Prior art: GitLab's job-level `secrets:` keyword (`vault:`, `aws_secrets_manager:` with an
    `id_token`) has this shape. GitHub has no native feature; its recommended setup is OIDC plus a
    step action, which resolves inside job code and cannot be authorized by the server.
  - The key is named `external-secrets` because `secrets` on a job already means the mapping passed
    to a reusable workflow.
- **Details**:
  - Allowed only on jobs with steps (added to `stepsJobKeys`). Jobs of a called reusable workflow
    declare their own; authorization still uses the repository the run executes in (FR-018).
  - Names follow the stored-secret name rules. A name that equals `GITHUB_TOKEN`/`GITEA_TOKEN` is
    rejected. An external declaration shadows a stored secret of the same name for that job only.
  - The key is removed from the payload sent to the runner.
  - `connection`, `key` and `version` are literal. Only `path` accepts `${{ }}`.
- **Alternatives considered**:
  - *Expression function such as `${{ secrets.external('conn', 'path', 'key') }}`* (the PRD's
    illustrative form): the runner evaluates expressions, so the server would have to find and
    rewrite expressions in every string of the job, and could not see ones inside composite
    actions. Rejected.
  - *Single compact string (`conn:path#key@version`)*: delimiter injection through substituted
    values. Rejected.
  - *New runner RPC to resolve lazily*: needs a protocol and runner change outside this repository.
    Rejected.

### D2. Dynamic paths

- **Decision**: `path` is evaluated once on the server when the job is picked, with the contexts
  the server already has at that moment: `github`/`gitea`, `inputs`, `vars`, `matrix`, `strategy`
  and `needs`. A reference to any other context (`secrets`, `env`, `steps`, `job`, `runner`) fails
  the job with `unresolvable_at_job_start`. The result is taken as text and is never evaluated
  again.
- **Rationale**: FR-015. These are exactly the values "known when the job starts"; the same
  evaluator already computes `runs-on`, `if` and concurrency groups on the server.
- **Alternatives considered**: evaluating at run creation — rejected, `needs` outputs and matrix
  values are not final then.

### D3. Path validation and grant matching

- **Decision**: The final path is validated, not repaired. It must be 1–512 bytes, made of segments
  separated by single `/`, each segment matching `[A-Za-z0-9_.@=+-]+` and not equal to `.` or `..`.
  No leading or trailing `/`. Anything else (`%`, `\`, `*`, `?`, whitespace, control characters,
  empty segments) is refused with `invalid_reference`. A grant is a validated prefix that either
  ends in `/` (subtree) or names one exact path; a path is granted when it equals a grant or starts
  with a grant ending in `/`. Matching is case-sensitive.
- **Rationale**: FR-016, SC-002. An allow-list of characters removes the need to reason about each
  encoding trick, and rejecting instead of normalizing means the string that was authorized is
  byte-for-byte the string sent to the backend.
- **Alternatives considered**: `path.Clean` then match — rejected, the backend may interpret the
  original differently from the cleaned form.

### D4. Backend-side identity and the role of the stored credential

- **Decision**: Every read is made with a credential the backend issued to that one job in exchange
  for a Gitea-signed job identity token. Gitea mints the token itself (same signer and claims as
  the existing Actions OIDC endpoint, audience set per connection) without requiring the workflow
  to hold `id-token: write`.
  - **Vault**: `POST /v1/auth/<jwt_mount>/login` with the connection's role and the job token. The
    Vault administrator binds the role to Gitea's issuer and writes policies templated on the
    `repository_id` claim. The resulting Vault token is used for this job's reads only.
  - **AWS**: `sts:AssumeRoleWithWebIdentity` with the connection's role ARN, the job token, and
    `RoleSessionName = gitea-<repoID>-<runID>-<jobID>`.
  - The connection's **stored credential** is a *management credential* that cannot read secrets:
    for Vault an AppRole (`role_id` + encrypted `secret_id`) whose policy allows only
    `auth/token/renew-accessor`, `auth/token/revoke-accessor` and `sys/leases/renew`. It is needed
    only for leased secrets and passthrough, and is optional otherwise. AWS connections store no
    credential.
- **Rationale**: FR-022, FR-023, SC-006. A shared connection credential makes all repositories one
  principal, which the spec forbids. With per-job login the backend decides per repository and its
  audit log names the repository. Keeping the stored credential unable to read anything means a
  leak of Gitea's database plus `SECRET_KEY` does not expose backend secrets, and FR-029 ("never the
  stored credential or anything derived from it") holds by construction.
- **Details**:
  - The job token is passed in the request body only, never logged, and expires in 5 minutes.
  - AWS: the token minted for an AWS connection additionally carries the
    `https://aws.amazon.com/tags` claim with `repository_id` and `repository_owner_id` principal
    tags so IAM policies can use `aws:PrincipalTag/repository_id`. **VERIFY** the claim format and
    the `sts:TagSession` trust requirement. Attribution through `RoleSessionName` and the `sub`
    recorded by CloudTrail does not depend on this.
- **Alternatives considered**:
  - *Connection credential reads, Gitea filters* (the PRD's text): violates FR-022. Rejected.
  - *Child tokens of a connection token carrying repository metadata*: Vault policies cannot be
    templated on token metadata, so a per-repository deny in the backend would not work. Rejected.
  - *Persist each job's backend token encrypted so no management credential is needed*: stores live
    secret-reading tokens in the database. Rejected in favor of storing only the token accessor.

### D5. First-release backends

- **Decision**: HashiCorp Vault (KV v2 for versioned static secrets, any other mount for leased
  credentials) and AWS Secrets Manager. Both are implemented as small HTTP clients behind one Go
  interface in `modules/secretbackend`, using an `http.Client` supplied by the caller.
- **Rationale**: FR-005. AWS Secrets Manager names are path-like (`apps/billing/db`), so the same
  path-prefix grant model applies unchanged; values are commonly JSON objects, which fits `key`.
  Raw HTTP keeps every request on the egress-checked transport (FR-007); vendor SDKs bring their
  own HTTP stacks, credential chains and metadata-endpoint probing.
- **Details**:
  - Vault reference `path` is the full logical path including the mount (`secret/apps/billing/db`).
    If the first segment is one of the connection's KV v2 mounts the read is
    `GET /v1/<mount>/data/<rest>[?version=N]` and `key` selects from `data.data`; otherwise it is
    `GET /v1/<path>`, `key` selects from `data`, and `version` is refused. Grants apply to the
    full logical path.
  - AWS `path` is the secret name, `version` a version ID (`AWSCURRENT` when omitted). `key`
    selects a field of a JSON `SecretString`; `key` may be omitted for AWS to take the whole string.
  - AWS request signing uses `github.com/aws/aws-sdk-go-v2/aws/signer/v4` (core module only, no
    service clients). This is a new `go.mod` dependency, justified by not hand-writing SigV4.
    `AssumeRoleWithWebIdentity` itself is an unsigned form POST.
- **Alternatives considered**: GCP Secret Manager and Azure Key Vault (plain bearer REST, no
  signing) — their secret names are flat, which weakens prefix grants to string prefixes; minio-go's
  signer — its service name is fixed to S3/STS; hand-written SigV4 — avoidable risk.

### D6. Where and when resolution runs

- **Decision**: In `services/actions`, after the task is claimed and before the payload is returned
  to the runner (`buildRunnerTask`). The task-pick semaphore is released after the claim so that
  resolution does not hold it. All references of the job are resolved concurrently under one
  deadline, `[actions] EXTERNAL_SECRETS_RESOLVE_TIMEOUT` (default 4s). On refusal, failure or
  deadline the task is stopped as failed, the outcome is recorded, anything already issued is
  released, and nothing is delivered. If the runner's request is cancelled first, the existing
  release path returns the job to the queue and anything issued is released.
- **Rationale**: FR-019, FR-021, SC-009. This is the single point every job passes immediately
  before it starts, including re-runs (a re-run creates a new task, so nothing is reused). The
  default deadline is below the runner's default fetch timeout (5s) so a decision is always reached
  while the runner is still waiting; operators who raise it must raise the runner's `fetch_timeout`
  too. Releasing the semaphore keeps one organization's slow backend from blocking other
  organizations' task picks.
- **Alternatives considered**: resolving when the run is created — values would sit in memory or
  storage until a runner arrives and miss rotations; resolving in a background worker before the
  job becomes pickable — same problem plus a new job state.

### D7. Order of checks (authorization before any backend call)

1. Feature enabled, else `feature_disabled`.
2. Trigger trusted — the same predicate stored secrets use, extracted into one shared function —
   else `untrusted_trigger`. Approval of a fork run does not change it.
3. Declaration well-formed, path evaluated (D2) and validated (D3).
4. Connection looked up by name **within `run.Repo.OwnerID` only**, and enabled.
5. Usage policy permits `run.RepoID`.
6. Final path within that repository's grants (or the connection-wide grants for "all").
7. Only now: login as the job (D4) and read.

Steps 4 and 5 produce the same job-facing reason `connection_unavailable` (FR-019). Step 6 gives
`path_not_granted`. User-owned repositories simply find no connection at step 4.

### D8. No value is retained between jobs

- **Decision**: Resolved values are never kept after the task payload is built. Within one job,
  references to the same connection, path and version share one backend read. Per-job backend
  tokens are not shared either.
- **Rationale**: FR-024 allows reuse only after confirming with the backend, as the requesting
  repository, that the value is current and readable. For both backends that confirmation is an
  authenticated call of the same cost as the read itself, so a cache would save nothing while
  adding the exact risk the spec's Assumptions section calls out. Not retaining satisfies FR-024,
  FR-025, US2-AS7 and SC-004 by construction.
- **Consequences (deviation to note)**: the connection has no "retained-value lifetime" setting;
  the "reused" flag in resolution records is always false; reuse ratio and rotation-to-effect time
  (FR-034) are structurally zero and are documented rather than measured.
- **Alternatives considered**: per-repository cache with metadata revalidation (Vault KV metadata
  read, AWS `DescribeSecret`) — one round trip either way, extra backend permissions, more code.

### D9. Leases

- **Decision**: Vault only. When a read returns a `lease_id`, or a passthrough token is issued,
  Gitea keeps the job's Vault token alive instead of revoking it straight after resolution, and
  records the token **accessor**, the lease IDs and the expiry in `action_secret_lease`, tied to the
  task. A cron task (`@every 30s`) renews tokens and leases of running tasks with the management
  credential and revokes by accessor for tasks that are done; a notifier on job status change
  triggers the same release immediately. Revoking the job token makes Vault revoke every lease it
  created. If a renewal is rejected the row is marked revoked, the event is recorded and renewal
  stops. If a lease or passthrough is requested on a connection without a management credential the
  job fails with `lease_unsupported`.
- **Rationale**: FR-026, SC-005. Rows keyed by task give "one lease per job, never shared" for
  free. The accessor is an identifier, not a credential, so the database never holds a job's token.
  Cron plus notifier covers every way a job can end, including lost runners and Gitea restarts.
- **Alternatives considered**: in-memory renewal goroutines — lost on restart and wrong with more
  than one Gitea process.

### D10. Passthrough

- **Decision**: Off by default, per connection. Available for Vault connections that have a
  management credential and a dedicated `passthrough_role`; not offered for AWS.
  Issuance: log in as the job with the passthrough role, read the token's effective ACL from
  `sys/internal/ui/resultant-acl`, and hand the token out only if every non-system path it can
  access lies within the job's Gitea path grant. Otherwise revoke it and fail with
  `passthrough_scope_too_broad`. The token is tracked and revoked like a lease (D9) and delivered
  as a masked secret.
- **Rationale**: FR-028–FR-030, US5. The token comes from the job's own identity, so backend policy
  and attribution apply and the stored credential is not involved. Vault has no way to intersect
  policies at token creation, so the bound to Gitea's grant is enforced by checking what Vault
  itself says the token can do, failing closed. AWS STS credentials cannot be revoked when a job
  ends, so FR-029 cannot be met there (US5-AS4).
- **VERIFY**: availability and response shape of `sys/internal/ui/resultant-acl` across supported
  Vault versions. If it cannot be relied on, passthrough stays unavailable for Vault as well, which
  the spec permits.
- **Alternatives considered**: Gitea writes a Vault policy from the grant and mints a token with it
  — requires a stored credential that can write policies and mint tokens, i.e. one that can read
  everything. Rejected.

### D11. Outbound safety

- **Decision**: One `http.Client` for all backend calls, built on
  `egress.NewSecurityPolicy("actions-secret-backend").NewHTTPTransport()`, with redirects disabled
  (`CheckRedirect` returns `http.ErrUseLastResponse`), response bodies size-limited, and per-request
  contexts. Endpoints must be `https`. A connection may carry a PEM CA bundle that is added to the
  trust roots for that connection only; verification is never disabled. Save-time validation also
  calls `CheckHostIPs` to reject obviously forbidden endpoints early.
- **Rationale**: FR-007, FR-008, SC-008. The transport checks the address at dial time, which covers
  DNS changes. Not following redirects is stricter than re-checking them and prevents `X-Vault-Token`
  from being forwarded to another host. Private Vault servers are the common case, so operators
  list them in `[security] ALLOWED_HOST_LIST`, and an internal CA is realistic.
- **Alternatives considered**: a dedicated allow-list setting for secret backends — more
  configuration for the same control; can be added later without changing behavior.

### D12. Health checks

- **Decision**: On save and from a cron task (`@every 10m`): Vault `GET /v1/sys/health`
  (unauthenticated) plus a management-credential login when one is stored; AWS a TLS request to the
  regional endpoint. Only status (`ok`/`unreachable`/`denied`/`blocked`), a reason category and the
  time are stored and shown. Response bodies are discarded.
- **Rationale**: FR-009, US6-AS4, and the edge case about not reflecting internal responses.

### D13. Records, job summary and metrics

- **Decision**:
  - Every attempt writes a row to `action_secret_resolution` (no values, tokens or credentials).
    A public reason category is shown to anyone who can view the job; a free-text detail derived
    from Gitea's own classification (never the backend's response body) is visible to organization
    owners only.
  - The job view lists the job's rows (connection, path, key, outcome, reason). This is rendered
    from the table, not written into the runner-owned step summary rows.
  - Connection, policy and grant changes, and refused resolutions, are recorded in the existing
    audit log as `organization:secretbackend:*` actions.
  - The Prometheus collector exposes organizations with connections, resolutions by outcome, and
    leases issued/active.
- **Rationale**: FR-031–FR-034, US6. Resolution attempts are per-job and high-volume, so they get
  their own table and are deleted with their run; configuration changes and refusals are what
  owners and reviewers look for in the audit log.

### D14. Environments

- **Decision**: Not implemented in this release: no environment fields in the data model, UI or API.
- **Rationale**: Gitea cannot establish that a job is entitled to an environment (see Findings), and
  FR-012 forbids trusting the name in the workflow file. A restriction that can never be satisfied
  is dead code. When Gitea gains environments, the restriction is added as an additional condition
  in step 5 of D7 and must fail closed.

### D15. Lifecycle of connections, repositories and jobs

- Rename, disable, delete or policy change: lookups happen at resolution time (D7), so later jobs
  are refused (FR-013). Disable and delete also release the connection's outstanding lease rows.
- Repository transfer or deletion: the repository's grant rows are deleted; after a transfer the
  old organization's connections are no longer looked up anyway.
- Organization deletion: its connections, grants and lease rows are deleted.
- Re-run: a new task, resolved afresh.

### D16. Configuration and migration

- **Decision**: `[actions] EXTERNAL_SECRETS_ENABLED = false` and
  `EXTERNAL_SECRETS_RESOLVE_TIMEOUT = 4s`, documented in `custom/conf/app.example.ini`. One
  migration (370, `modelmigration/v29`) creates the four tables.
- **Rationale**: FR-001; `docs/development.md` requires the example ini and a migration for new
  persisted structs.

## Open items carried into implementation

| Item | Why open | Fallback |
|------|----------|----------|
| AWS session-tag claim format (D4) | Not verifiable offline | Ship with `RoleSessionName` attribution only |
| Vault `resultant-acl` endpoint (D10) | Internal endpoint | Passthrough unavailable for Vault |
| Runner default `fetch_timeout` assumed 5s (D6) | Runner lives in another repository | Adjust the default of `EXTERNAL_SECRETS_RESOLVE_TIMEOUT` |
| Runner tolerance of unknown job keys | Not checked | None needed; the key is stripped from the payload |

## Results of the open items (recorded during implementation)

| Item | Task | Result | Consequence |
|------|------|--------|-------------|
| Runner default `fetch_timeout` (D6) | T002 | Confirmed as `5s` in the runner's `config.example.yaml` | `EXTERNAL_SECRETS_RESOLVE_TIMEOUT` keeps its default of `4s` |
| AWS session-tag claim format (D4) | T025 | Could not be confirmed | The fallback applies: the token carries no session-tag claim and attribution in AWS is by `RoleSessionName` (`gitea-<repository_id>-<run_id>-<job_id>`) only; role trust policies condition on `sub` and `aud` |
| Vault `sys/internal/ui/resultant-acl` (D10) | T045 | Confirmed from the Vault source (`vault/logical_system.go`): the response `data` holds `root`, `exact_paths` and `glob_paths`, each path mapping to its `capabilities`; glob paths may contain `+` segment wildcards. Vault documents the endpoint as internal, without a compatibility guarantee | Also confirmed against a Vault 2.2.3 dev server: a token of a JWT role with one policy returned only that policy's prefix after the default policy's own paths (under `cubbyhole/`, `auth/`, `sys/` and `identity/`) were filtered out. T047 and T048 are implemented. The check fails closed: a response without `root`, an error or any unknown shape refuses the token with `backend_error`, a root policy or any readable path outside the grant refuses it with `passthrough_scope_too_broad`, and the token is revoked in both cases |
| Runner tolerance of unknown job keys | T022 | Not checked | None needed: `external-secrets` is removed from the payload sent to the runner, which the integration test asserts |

## Manual walkthrough (T060)

The walkthrough of quickstart.md with a running Gitea and a registered runner was **not run**: no
runner and no AWS account were available in the implementation environment. Rows 1–18 and section 6
remain to be walked through before release.

What was run by hand instead: the Vault client of `modules/secretbackend/vault.go` against a Vault
2.2.3 dev server with TLS, a JWT auth method trusting a locally generated key, a KV v2 mount and a
management AppRole limited to `auth/token/renew-accessor`, `auth/token/revoke-accessor` and
`sys/leases/renew`. Confirmed: login with a signed job token and rejection of a bad signature
(`backend_denied`); latest and pinned KV v2 versions; `backend_denied` for a path outside the Vault
policy; `not_found` for a missing key, a missing path, a deleted secret and a missing version; the
health check with a right and a wrong management credential; renewal and revocation of the job
token by accessor, after which the token is refused and no longer renewable; the resultant ACL of a
narrow and a broad role; and revoke-self. Not exercised against the real Vault: leased credentials
of a dynamic engine (no database was available) and namespaces.

The remaining behavior is covered against fakes as follows.

| Quickstart rows | Automated coverage |
|-----------------|--------------------|
| 1–5, 7–12 | `TestActionsExternalSecrets` and `TestAPIOrgSecretBackends` (TLS fake Vault, mock runner) |
| 6, 10 (disabled connection) | `TestResolveExternalSecrets` |
| 13–15 | `TestExternalSecretLeases` (fake leases; a real dynamic engine and a killed runner were not exercised) |
| 16–18 | `TestResolveExternalSecrets/Passthrough`, `TestVaultLeasesAndPassthrough` |
| Section 6 (AWS) | `modules/secretbackend/aws_test.go` against an `httptest` server only; no request was ever sent to AWS |

Not covered by any automated check: masking of the value in the job log by a real runner (row 1),
the backend's own audit log entries (rows 1 and 9), and behavior against real Vault and AWS
response formats beyond what the fakes reproduce.
