# Data Model: Deployment Environments & Approval Gates

## Entities

### ActionEnvironment

Repository-scoped deployment target.

- `ID`, `RepoID`, `Name`, normalized name key, optional `URL`, timestamps.
- Unique by `(RepoID, normalized name)`; case-insensitive names resolve to the same environment.
- Holds current reviewer configuration, minimum approval count, wait duration, and branch/tag rule mode. Rule changes affect new deployment attempts only.
- Deleting an environment removes its current configuration and values, but does not cascade-delete deployment attempts or audit records.

### ActionEnvironmentReviewer

Current configured reviewer principal for an environment.

- `EnvironmentID`, principal type (`user` or `team`), and user/team ID.
- Unique by environment and principal. Attempt policy snapshots copy these identifiers so edits do not rewrite pending requirements.
- Team membership and repository write permission are checked when a decision is submitted.

### ActionEnvironmentBranchPolicy

Typed allow rule for a source ref.

- `EnvironmentID`, ref type (`branch` or `tag`), pattern, and stable ID.
- A branch rule never matches a tag. Wildcards follow GitHub's documented behavior where `*` does not match `/`.
- No rows means unrestricted refs.

### ActionEnvironmentSecret

Write-only secret scoped to one environment.

- `ID`, `EnvironmentID`, uppercase name, encrypted value, and timestamps.
- Unique by `(EnvironmentID, name)`; API/UI listing returns metadata only.
- Value uses Gitea's existing secret encryption helper. Audit events record the name and operation, never the plaintext or ciphertext.

### ActionEnvironmentVariable

Non-sensitive value scoped to one environment.

- `ID`, `EnvironmentID`, uppercase name, value, and timestamps.
- Unique by `(EnvironmentID, name)`.
- Delivered to a runner only after the environment gate passes. For duplicate names, environment scope overrides repository, organization, and instance variable scopes in the task payload.

### ActionEnvironmentDeployment

Durable gate/deployment attempt for one targeted Actions job.

- `ID`, `RepoID`, `RunID`, `RunAttemptID`, `RunJobID`, environment ID and captured environment name.
- Captures commit SHA, workflow identity, source ref/type, request time, eligibility time, final time, and outcome.
- Stores an immutable protection-rule snapshot including reviewer principals, required distinct approval count, timer duration, and branch/tag rules.
- Unique for the run job attempt and environment. A rerun of the same logical job on the same commit/environment links to the prior approved attempt and reuses its captured policy and approvals; a new run or changed commit needs a new review.
- State moves from `pending` to `approved` when all protections pass, then `succeeded` or `failed` when the job completes. Rejection, disallowed ref, deleted/disabled environment, or cancellation records a terminal blocked outcome and never releases values.

### ActionEnvironmentReview

Immutable reviewer decision associated with a deployment attempt.

- `ID`, deployment ID, reviewer user ID, decision (`approved` or `rejected`), optional comment, and decision timestamp.
- Unique by `(DeploymentID, ReviewerID)` so duplicate submissions cannot increase the approval count.
- Only configured users or current members of configured teams with repository write access may decide; the initiating user may not decide. Each user counts once even if present through multiple reviewer entries.
- A rejection prevents execution. Previously accepted approvals remain valid when another reviewer changes their team membership later.

### Environment audit integrity state

Chain head for `actions:environment` audit events, retained after environment deletion.

- Repository/environment identity, sequence number, and latest event digest.
- The standard Gitea audit event remains the searchable/displayable record. Its metadata contains sequence, previous digest, and HMAC-SHA256 digest over canonical event fields using the instance secret key.
- Event insertion and head update are atomic. Environment-family events are exempt from ordinary retention deletion; chain validation detects altered, missing, reordered, or truncated rows.
- Event data contains actor/system identity, repository, environment, commit when applicable, timestamp, decision/result, and rule outcome. It never contains environment secret values.

### Workflow job environment target

Parsed job-level target persisted with the Actions job payload/model.

- Environment name and optional workflow-declared URL.
- The target is resolved in the job's repository after job dependencies and conditions are satisfied. A missing environment or disabled feature fails closed.
- The target name alone is available during ordinary workflow parsing; environment secrets and variables are not inserted into the run-wide expression map.

## Relationships

- Repository `1 → many` environments.
- Environment `1 → many` reviewers, branch policies, secrets, and variables.
- Actions run `1 → many` run attempts and jobs; each job attempt may create an environment deployment attempt.
- Deployment attempt `1 → many` reviewer decisions.
- Deployment attempts and audit events retain captured repository, environment name, and commit identity after environment deletion.

## Validation Rules

- Environment names are non-empty and compared case-insensitively within a repository.
- Reviewer entries must resolve to an existing user or a team in the repository owner's organization. Minimum approvals must be positive when reviewer protection is enabled.
- Wait duration is zero when disabled; otherwise it is a bounded whole-minute duration, using GitHub's 1-minute to 30-day range.
- Branch and tag patterns are stored separately and matched against the source ref type.
- Secret and variable names use existing Actions name normalization and per-scope uniqueness conventions.
- Reviewer decisions require repository write access, configured eligibility, current team membership where relevant, and a reviewer distinct from the deployment initiator.

## State and Evaluation Rules

1. When a targeted job has completed `needs` and `if` evaluation, resolve its environment. Unknown or disabled targets fail the job before it can enter the runner queue.
2. Create a deployment attempt and capture the current rules, source ref, commit, workflow, and request timestamp.
3. Evaluate ref policy, wait expiration, and required distinct reviewer count. All configured requirements must pass. Reviewer decisions can be recorded while the wait timer runs.
4. Keep the Actions job blocked while any requirement is pending. Once all pass, allow normal concurrency admission and runner assignment.
5. Only when building the runner task, merge decrypted environment secrets and environment variables into that job's task payload. Continue to apply existing fork pull request secret restrictions.
6. Record completion and final outcome. Review context compares the candidate commit with the most recent successful deployment commit for that environment; if none exists, show that no prior success is available.
