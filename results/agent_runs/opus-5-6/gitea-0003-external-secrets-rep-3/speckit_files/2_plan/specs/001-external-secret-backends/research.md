# Research: External Secret Backends

Facts marked **(verified)** were checked in this repository, in the `actionslib` 1.5.2 or runner 1.0.8 source, in the Vault source, or in vendor documentation while planning.

## R1. How values reach the runner

**Decision**: Rewrite the payload just before delivery. Each distinct reference becomes `secrets.GITEA_EXT_<n>` and its value is added to `Task.Secrets` under that name.

**Rationale**:
- `secrets.ext(...)` is not valid in the shared expression grammar, so an unmodified runner would reject it.
- `Task.Secrets` is delivered only in the fetch response and is not stored. **(verified)**
- The runner masks every line longer than one character of each secret. **(verified)**
- Users cannot create secrets starting with `GITEA_`. **(verified)**
- No runner release is needed, so the "runner too old" assumption in the spec does not arise.

**Alternatives considered**: A new runner RPC would need a protocol change and a minimum runner version. Adding `ext` to `actionslib` would need releases of both projects and still leave the value transport open.

## R2. Parsing and expanding references

**Decision**: Add a scanner to `modules/actions/jobparser` that walks every scalar in the stored single-job workflow, finds `secrets.ext(...)` and `secrets.ext_token(...)` inside expressions, and returns the references and a rewrite function.

- The connection and key must be string literals. The path is a literal with embedded `${{ }}`, or an expression.
- Path expressions are evaluated once against a restricted environment: `inputs`, `vars`, `matrix`, and from `github`/`gitea` only `repository`, `repository_id`, `repository_owner`, `ref`, `ref_name`, `ref_type`, `sha` and `environment`. Anything else is rejected by inspecting the syntax tree before evaluation.
- `environment` is the job's declared environment. It exists only inside reference paths.
- `jobparser.newJobEvaluator` already restores the single matrix combination and its escaping. **(verified)**
- References in fields the server evaluates are rejected during static validation: job `if`, `name`, `runs-on`, `strategy`, `concurrency`, `continue-on-error`, `environment`, `run-name`, and a caller's `with` and `secrets`.
- `secrets.ext` without parentheses keeps meaning a stored secret named `EXT`.

**Finding**: `jobparser.Job` has no `environment` field, so the key passes validation but is lost from stored payloads. **(verified)** It must be added to the struct and `Clone`, and removed again from the runner payload so runners see no change. Jobs queued before the upgrade have no environment and cannot use environment-restricted grants.

**Alternatives considered**: Text substitution with regular expressions cannot handle nested quotes safely. Rewriting at queue time would store expanded paths and fix them before the job starts.

## R3. When to resolve, and for how long

**Decision**: Resolve synchronously in `FetchTask`, after the claim and outside the task-pick limiter. One try may use the request's deadline less 1 s, or 4 s when there is none. Temporary failures release the claim and requeue the job with back-off (2, 4, 8 s) until 30 s after its first try.

**Rationale**:
- The runner cancels a fetch after `fetch_timeout`, 5 s by default. **(verified)** Blocking for 30 s would never deliver a job.
- `ReleaseTaskForRunner` already returns an undelivered job to the queue. **(verified)**
- `MAX_CONCURRENT_TASK_PICKS` defaults to 16 per process. **(verified)** Holding a slot during backend calls would let one slow backend stop all jobs.
- The connect library passes the runner's timeout to the server as a request deadline. **(verified)**
- Retry state is two timestamps on the job. Values are never held between polls, so any Gitea process can serve the next one.
- A runner that is told the latest tasks version stops looking until something changes. When a job was requeued or deferred, the response must leave the version unchanged, as throttling does today. **(verified)**

Reads run in parallel, limited to 10 simultaneous requests per connection and process, matching how the existing pick limit is scoped. Waiting for a slot counts against the budget.

**Failing a job before its first step**: The message goes to the task log. `StopTask` with a failure status marks every unstarted step as failed, and the page then assigns no log lines to "Set up job", hiding the message. **(verified)** The steps must therefore be set to skipped first, which `StopTask` leaves alone.

**Alternatives considered**:
- *Prepare in the background and hold values for the next poll*: the next poll may reach another process, and holding values across requests is the cache FR-031 forbids.
- *Resolve before claiming*: two runners could resolve the same job, and refused jobs would have no task to log to.

## R4. Deciding whether a run is trusted

**Decision**: Store `trusted` or `untrusted` on `action_run` at insertion, with unset meaning unknown. Resolution requires `trusted` and a fresh check that the triggering user, and the user who re-ran it, can still write code.

| Situation at insertion | Result |
|------------------------|--------|
| `IsForkPullRequest` is set | untrusted |
| Event concerns a pull request, including comments and reviews | load the pull request; untrusted if from a fork, AGit, or not found |
| Scheduled run | trusted |
| `workflow_run` | untrusted unless the upstream run is trusted and the user can write code |
| Started with a job token | trust of the run that owns that task |
| Any other event | trusted if the user can write code |
| Error or anything unrecognized | untrusted |

**Rationale**:
- `IsForkPullRequest` alone is not enough. Pull request and comment events set it, but a `workflow_run` started by a fork's run has no pull request attached, so the flag is false there. **(verified)** It also says nothing about who commented on an issue.
- The task ID behind a job token is available on the acting user only while the run is being created. **(verified)**
- Recording the result means gaining write access later cannot raise an old run's trust (FR-022).
- `GetSecretsOfTask` lets `pull_request_target` runs from forks use stored secrets. **(verified)** This stays as it is and is not reused here.

**Alternatives considered**: Computing trust only at job start loses the job-token origin and allows it to change over time.

## R5. Grants, paths and environments

**Decision**:
- Grants hold a repository scope, path patterns and optional environment rules. Repositories are referenced by ID, and the repository's current owner must match the connection's owner on every check.
- Path segments may contain `A–Z a–z 0–9 _ . + = @ ~ -`. Empty, `.` and `..` segments and leading or trailing slashes are refused. A whitelist removes encoding, query, fragment and control characters in one rule.
- In patterns, `*` is one whole segment and a final `**` is one or more segments. The first segment must be literal.
- For Vault, `sys`, `auth`, `identity` and `cubbyhole` cannot be granted or referenced: `auth/token/lookup-self`, for example, would return Gitea's own job token.
- An environment rule matches when the job's evaluated environment is equal to the rule's, `run.Ref` matches one of its branch or tag patterns, and `git_model.IsRefProtected` is true now.

**Rationale**: `run.Ref` is `refs/pull/<n>/head` for pull request events, including `pull_request_target`. **(verified)** Using it, rather than the workflow context's rewritten `github.ref`, keeps environment grants away from every pull request run, as the spec requires.

**Consequence**: AWS secret names that start with `/` or contain unlisted characters cannot be referenced. This is documented.

## R6. The per-job identity

**Decision**: Sign a 5 minute JWT with a **separate issuer** (`<AppURL>api/actions/secrets-oidc`) and a **separate key**. Claims are listed in [contracts/backend-identity.md](contracts/backend-identity.md). The environment is included only after its rule has been verified.

**Rationale**: Jobs with `id-token: write` can request a token from the existing issuer for any audience. **(verified)** Audience or an extra claim would therefore separate the two only if every backend administrator checked it. A different issuer and key separates them cryptographically.

The subject uses IDs next to names, like the existing tokens, so a recreated repository name does not match.

**Alternatives considered**: Reserving an audience on the existing issuer would change the current feature and depends on a denylist.

## R7. Network safety

**Decision**: One HTTP client factory built on `egress.NewSecurityPolicy("actions-secret-backends").NewHTTPTransport()`, plus the connection's CA, TLS 1.2 or later, no redirects and a 4 MiB response limit. Endpoints must be `https` without user info, query or fragment.

**Rationale**:
- The egress transport checks the resolved address when dialing, which stops DNS changes after saving. **(verified)**
- Refusing redirects is stricter than FR-008 requires and avoids sending a backend token to another host. Vault standby nodes should be reached through their load balancer or with request forwarding.
- Users see "not reachable or not allowed" for both cases, so the test button cannot be used to map internal networks.

**Limit**: With an outbound proxy configured, Gitea checks the proxy and the proxy restricts the target. This is the existing instance policy and is documented in `app.example.ini`. **(verified)**

## R8. Vault

**Decision**: A small HTTP client. Two authentication methods:

| Method | Stored credential | Job identity |
|--------|-------------------|--------------|
| `jwt` (recommended) | none | Log in with the job's JWT to a Vault role |
| `approle` | role ID and secret ID | Log in, create an orphan token through a token role with an entity alias for the repository, then revoke the login token |

For `approle` the alias is `gitea-repo-<id>`, or `gitea-repo-<id>-env-<environment>` when an environment was verified. Vault administrators attach policies to that entity. Vault creates an unknown entity without policies, so an unprepared repository gets no access. **(verified)** Run data goes into the token's metadata.

After every login Gitea verifies, and otherwise revokes the token and fails:
1. The token is not root, is a service token and expires within 1 hour.
2. Its metadata contains the expected `repository_id` and `run_id`, and `environment` if verified. This makes Vault's audit log attributable (FR-024, SC-005).
3. Its effective permissions, from `sys/internal/ui/resultant-acl`, are read or list on paths covered by the job's grants for this role, plus a fixed list of token self-management paths (FR-025).

The endpoint returns exact, prefix and segment-wildcard rules, and Vault's `default` policy allows it. **(verified)** It is marked internal, so an unexpected response is a failure.

Other choices:
- Reads are grouped by path, so a username and password from a dynamic secret come from the same credential.
- KV version 2 is recognized by its `data` and `metadata` objects, and the version is recorded.
- String values are used as they are. Other JSON values are encoded. A missing or null key is an error.
- A job matching grants with different Vault roles gets one identity per role.

**Alternatives considered**: The official Go client adds a large dependency tree for about ten calls. Batch tokens cannot be renewed or individually revoked. Creating Vault policies from Gitea would require near-administrative rights.

## R9. AWS Secrets Manager

**Decision**: The AWS SDK v2 with explicit configuration and Gitea's HTTP client.

| Method | Stored credential | Job identity |
|--------|-------------------|--------------|
| `web_identity` (recommended) | none | `AssumeRoleWithWebIdentity` with the job's JWT |
| `access_key` | access key ID and secret | `AssumeRole` with session tags |

- Every session carries an inline session policy that allows `secretsmanager:GetSecretValue` only on the secrets the job references, plus `kms:Decrypt` only through Secrets Manager. The effective permissions are the intersection with the role's own. **(verified)**
- Session policies are limited to 2,048 characters **(verified)**, so references are split across sessions.
- The session name `gitea-repo-<id>-run-<id>-<attempt>` appears in CloudTrail. Repository, environment and run are also session tags.
- Sessions last 900 s, the minimum **(verified)**, and are dropped from memory after the reads.
- The key names a top-level field of a JSON secret. `SecretString` selects the whole value.
- SDK retries are off; R3 owns retries.
- `config.LoadDefaultConfig` is not used, because it could pick up the server's own AWS identity.

**Rationale for the dependency**: It provides request signing and protocol handling that would otherwise be security-sensitive custom code. Only the needed modules are added.

## R10. Leases

**Decision**: One lease row per job identity token that must outlive resolution. It stores an encrypted handle: endpoint, CA, namespace, token, lease IDs and passthrough accessor. A worker runs every 15 s in each process.

- **Release** when the task is finished or gone, or when release was requested. Revoking the token revokes its leases and children.
- **Renew** at half of the remaining lifetime while the task runs.
- **Recheck** policy after a connection, grant or repository change, and release what is no longer permitted.
- Work is claimed with a conditional `UPDATE`, so processes do not collide and a crashed one is replaced.
- A failed release is retried with back-off until the lease expires. The handle is erased on every final state.
- Tokens used only for static secrets are released right after resolution.

**Rationale**: Jobs end through reports, cancellation, zombie cleanup, deletion and undelivered claims. Comparing with task state covers all of them, including future ones, and works after a restart. The row carries its own handle, so a connection can be deleted at once while its leases are still released.

When a lease reaches its maximum lifetime, the record says so at once. The job log gets the notice when the runner finalizes it: rows are acknowledged by position, so inserting one earlier would corrupt the log. **(verified)** For runners that report their own setup and cleanup steps, the last step's log range must be extended to include the notice, or the page will not show it.

**Alternatives considered**: Cron runs at minute granularity and is configurable by admins, which cannot promise SC-009. Hooks at each end path are easy to miss.

## R11. Passthrough

**Decision**: `secrets.ext_token('<connection>')`, Vault only. Gitea creates a child of the job's identity token with a policy named on the grant, `no_default_policy`, a 5 minute lifetime, and an explicit maximum equal to `ENDLESS_TASK_TIMEOUT`. Gitea renews it by accessor.

**Rationale**:
- Only the accessor is stored. An accessor cannot read secrets, so FR-031 holds.
- Vault's `default` policy lets a token renew itself. **(verified)** Leaving it out means a job cannot extend its token, so it expires within 5 minutes of the last renewal.
- Revoking the parent revokes the child.
- The child's effective permissions must be read or list on passthrough-enabled grant paths and nothing else. Otherwise passthrough is refused.
- AWS sessions last at least 15 minutes and cannot be revoked individually, so passthrough is unavailable there, as FR-039 requires.

**Alternatives considered**: A job-level workflow key would be a second syntax to parse and document. A function next to `secrets.ext` is explicit and gets masking from R1.

## R12. Records, audit and visibility

**Decision**:
- Management actions use the existing audit log. Four actions each for connections and grants, where they apply, follow `organization:secret:*`.
- Resolutions go to a separate `secret_backend_record` table, written even when the audit log is disabled, and pruned after `[audit] RETENTION_DAYS`.
- Health checks are a cron task, `check_secret_backends`, every 5 minutes. Vault is asked for `sys/health`; for AWS any HTTPS response counts. No credential is sent.
- The job page shows resolved references only to users who can write code. The server omits the field for everyone else.
- An admin page shows totals from the record and lease tables.

**Rationale**: `[audit] RECORD_OUTPUT` is disabled by default. **(verified)** FR-041 and FR-042 cannot depend on it, and per-job volume would crowd the audit log. FR-040 follows the instance's audit setting, and the documentation will tell administrators to enable it.

## R13. Rollout

**Decision**: `[actions] EXTERNAL_SECRETS = false`. While off, routes return 404 and jobs that contain a reference fail with a message. The lease worker still runs to finish outstanding leases. User documentation lives in the separate documentation repository, so it is a companion PR.

**Rationale**: `docs/development.md` requires a companion PR for every `app.example.ini` change. **(verified)** Jobs without references take the existing path after one check of the payload.

## R14. Prior art

- **GitLab** authenticates each job to Vault with an ID token, recommends roles bound to project and ref claims, masks the values, and fails the job if a secret is missing. **(verified)** The runner fetches there; here the server does, so that runner versions do not matter and the job never holds the resolution identity.
- **GitHub** has no native reference syntax for external stores in its OIDC documentation. It uses OIDC subjects with `environment:<name>` or `ref:<ref>`, now with immutable IDs. **(verified)** Our subject follows this form.
