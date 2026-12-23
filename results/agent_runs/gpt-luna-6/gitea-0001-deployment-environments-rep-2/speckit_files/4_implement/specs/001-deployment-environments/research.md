# Research: Deployment Environments & Approval Gates

## Repository findings

- Actions job definitions are parsed in modules/actions/jobparser and persisted in models/actions.ActionRunJob. The parser validator already recognizes the job-level environment key, but the current Job model does not retain it.
- Runner polling selects waiting jobs in models/actions.CreateTaskForRunner. The claim path creates an ActionTask and token, then services/actions.task.go assembles the runner payload and resolves repository/owner secrets and variables. The environment gate must run before task claim and before environment values are resolved.
- Existing Actions variables live in models/actions.ActionVariable. Secrets use models/secret.Secret, encrypted by modules/secret and resolved for jobs by models/secret.GetSecretsOfTask. Existing repository and organization APIs are implemented in routers/api/v1/repo/action.go and routers/api/v1/org/action.go.
- Repository audit records use models/audit.Event and services/audit. The existing audit UI filters by action family, so environment events can be visible through the established audit pages.
- Schema migrations are in modelmigration/v29; the newest migration in this checkout is v369. docs/development.md requires a new configuration option to be added to modules/setting and custom/conf/app.example.ini, with a companion configuration cheat-sheet update in the documentation repository.
- The repository’s constitution is the unfilled Spec Kit template. Its placeholders do not define enforceable project principles.

## Decisions

### Extend Gitea Actions’ existing model and dispatch path

**Decision**: Add repository-scoped environment models and services under models/actions and services/actions. Extend the parsed and persisted job with its target environment name. Evaluate the environment state in the existing runner job claim path before creating an ActionTask.

**Rationale**: This matches the current Actions flow and puts the security check before runner task tokens, secrets, and variables can be sent. It also avoids a second job scheduler.

**Alternatives considered**: A separate deployment scheduler or runner-side gate was rejected. A separate scheduler would duplicate job lifecycle coordination; a runner-side gate would release task payload and credentials before approval.

### Separate environment-scoped values from existing repository values

**Decision**: Store environment secrets and variables in environment-specific tables keyed by repository, environment, and normalized name. Environment names are case-insensitive, unique within the repository, and limited to 255 characters. Encrypt secrets through the existing secret module. Resolve them only for a job whose persisted environment target has passed its gates. Environment values override same-named repository/owner variables and secrets for that job only.

**Rationale**: Current secret and variable models encode user, organization, and repository scopes and have unique constraints designed for those scopes. Dedicated tables avoid changing those semantics and keep lookup isolated by environment. Existing Gitea secret encryption and write-only management behavior are reused.

**Alternatives considered**: Adding a nullable environment identifier to existing tables was rejected because it complicates current uniqueness and scope queries. Sending environment values to the runner before approval was rejected because a held job must not receive them.

### Represent the feature flag separately from global Actions enablement

**Decision**: Add an Actions environment setting, named ENVIRONMENTS_ENABLED in the Actions configuration, with a false default. When false, existing jobs without an environment target retain current behavior; targeted jobs fail before dispatch and receive no environment values.

**Rationale**: The specification requires an explicit opt-in while existing Actions are already enabled by default. Reusing the global Actions enabled switch would disable unrelated workflows.

**Alternatives considered**: Default-on behavior and repurposing actions.ENABLED were rejected because they contradict the rollout and backward-compatibility requirements.

### Persist deployment attempts and evaluate gates server-side

**Decision**: Persist a deployment attempt per targeted job attempt, including repository, environment, run, job, run attempt, commit, ref type/name, initiating actor, policy revision, wait deadline, and outcome. Accept an environment target as a string or an object with name; evaluate the supported Actions name expression contexts before gate lookup. Configure wait_timer in whole minutes from 0 through 43,200. A job is dispatchable only after server-side evaluation finds the environment present, the feature enabled, the ref allowed, the review quorum satisfied, and the wait elapsed. All rules are conjunctive. Keep held jobs in a dedicated non-runnable environment-wait status; reviewer decisions trigger immediate re-evaluation, and the existing Actions cron path re-evaluates expired timers and makes ready jobs runnable. Create attempts idempotently by job and run-attempt identity. Record approval decisions uniquely per deployment attempt and user; rejection is terminal for that attempt.

**Rationale**: Durable attempt state supports pending lists, audit records, retries, race-safe quorum decisions, and the required link between approval and the commit that runs. Unique actor decisions ensure a user in multiple configured teams counts once. The server remains the authority when web and API clients act.

**Alternatives considered**: In-memory holds were rejected because they are lost on restart and cannot provide a durable audit trail. A single approval counter was rejected because it cannot enforce distinct reviewers or attribute decisions.

### Revalidate reviewer eligibility and policy on decisions and retries

**Decision**: Check that each reviewer remains a configured user or team member with repository write access when recording a decision and when satisfying the quorum. Exclude the deployment initiator. Keep prior decisions for audit, but do not count a decision from a reviewer who is no longer eligible. Do not lower the configured quorum when membership changes. Reuse approvals and elapsed wait on retry only when run, job identity, commit, environment, and policy revision match; otherwise create a fresh gated attempt.

**Rationale**: This follows the spec’s current-membership and retry rules and handles simultaneous decisions safely through a transaction and unique (deployment attempt, actor) constraint.

**Alternatives considered**: Counting team membership at approval time forever or silently reducing the quorum was rejected because either allows stale authorization or weakens the configured gate.

### Preserve branch and tag identity

**Decision**: Store ref type and full ref separately. Evaluate branch patterns only against branch refs and tag patterns only against tag refs using Gitea’s existing glob facilities. A disallowed ref becomes a terminal denied attempt before task creation.

**Rationale**: The spec explicitly requires branch and tag matches to remain distinct, including same short names.

**Alternatives considered**: Matching only the short ref name was rejected because it can authorize a tag through a branch policy.

### Reuse audit pages and add verifiable environment history

**Decision**: Record environment configuration, secret/variable metadata, deployment decisions, denials, and completion as repository audit events with stable action names and metadata containing environment, run, job, commit, actor/system, and timestamp. Add a per-repository sequence and HMAC-backed hash chain with a signed head, expose verification status in the audit view, and exclude environment events from age-based audit deletion. Never include secret values. Keep event rows append-only through product interfaces.

**Rationale**: Existing audit actions are filterable in repository audit pages, while sequence and hash verification make modification and missing interior records detectable. A signed head also detects truncation while the head remains available. The existing SECRET_KEY is the signing trust boundary; changing it requires an explicit audit integrity migration or reported unverifiable status.

**Alternatives considered**: Plain audit messages alone were rejected because they cannot expose changes to retained records. A new disconnected audit UI was rejected because existing audit filtering already provides the user-facing surface. Tamper evidence against an operator who can alter both the database and the server’s signing key would require an external trusted checkpoint, which the spec places outside this release’s integrations; server and signing-key administrators remain trusted.

### Follow GitHub-compatible API shapes and Gitea authorization conventions

**Decision**: Expose repository environment CRUD and nested secrets/variables under the repository REST environment path, plus pending deployment and review endpoints. Use Gitea request/response structs, route permission middleware, pagination, and Swagger registration. Web handlers call the same services and authorization checks.

**Rationale**: This fits Gitea’s current Actions API structure and provides familiar environment management paths. GitHub’s API documents environment CRUD, scoped secrets, and pending deployment reviews. GitLab’s protected environments confirm distinct reviewer decisions and protection status as established CI/CD patterns.

**Alternatives considered**: Web-only management was rejected because FR-017 requires an automation interface. Separate web and API service rules were rejected because they risk authorization drift.

## Prior art checked

- Gitea issue [Enhanced Environment Variable Management](https://github.com/go-gitea/gitea/issues/32090) discusses repository environment profiles. Its linked [exploratory implementation commit](https://github.com/alexosumi/gitea/commit/1c64ce58dda47ffc93924e58c32f08d2cab19572) adds environment-scoped values, a job environment name, REST CRUD, and settings pages. The current checkout does not contain that work, and the proposal does not cover this specification’s approval quorum, wait timer, retry binding, or deployment audit requirements. The plan reuses the direction while adding those missing controls.
- GitHub’s [deployment environment REST API](https://docs.github.com/en/rest/deployments/environments) defines repository environment CRUD and protection-rule representation. Its [deployment review guide](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments) covers approval and rejection of held jobs. GitHub’s [workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) specifies string and object environment forms and supported expressions; its [deployment protection rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) give the 0–43,200 minute wait timer range and case-insensitive unique environment names.
- GitLab’s [protected environments guide](https://docs.gitlab.com/ci/environments/protected_environments/) describes restricting protected deployments and managing approvers. Its [deployment approvals guide](https://docs.gitlab.com/ci/environments/deployment_approvals/) counts one user once even when they belong to multiple approver groups.
- Existing repository patterns checked locally: models/actions/variable.go, models/secret/secret.go, services/actions/task.go, services/actions/variables.go, routers/api/v1/repo/action.go, routers/web/repo/setting/secrets.go, models/audit/audit_event.go, and services/audit/event.go.

## Resolved planning assumptions

- Environment names are unique case-insensitively within a repository, limited to 255 characters, and preserve the administrator’s spelling for display. Wait timers are whole minutes from 0 to 43,200.
- Workflow job targets accept a string environment name or an object with a name field; supported Actions name expressions are evaluated before policy lookup. The repository environment URL is the canonical configured URL; a workflow-defined dynamic URL is not part of this release. When reviewing a deployment, compare against the last successful deployment commit for the environment; if none exists, compare against the repository default branch.
- Reviewer team membership is resolved at decision and gate-evaluation time. Only current repository writers count.
- A wait deadline starts when that deployment attempt first reaches its environment gate. If the current wait duration changes while it is pending, recompute against the original arrival time; retries after a policy revision get a new attempt and wait.
- The project constitution file is an unfilled template, so repository documentation supplies the applicable implementation conventions.
