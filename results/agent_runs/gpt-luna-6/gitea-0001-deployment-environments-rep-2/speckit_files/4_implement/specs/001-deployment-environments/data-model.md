# Data Model: Deployment Environments & Approval Gates

All persisted records are repository-scoped unless noted. Foreign keys and indexes must follow Gitea’s XORM migration conventions and work on SQLite, MySQL, PostgreSQL, and MSSQL.

## ActionEnvironment

A configured deployment target owned by one repository.

- Fields: ID, RepoID, Name, NormalizedName, URL, WaitDuration, RequiredApprovals, PolicyRevision, CreatedUnix, UpdatedUnix.
- Uniqueness: RepoID plus NormalizedName; names are compared case-insensitively while the original spelling is displayed.
- Relationships: one repository; many reviewer principals, ref rules, secrets, variables, and deployment attempts.
- Validation: non-empty valid name of at most 255 characters; names compare case-insensitively; optional URL; wait timer is an integer from 0 to 43,200 minutes; RequiredApprovals is zero without a reviewer rule, defaults to one when reviewers are configured, and must be positive for a configured reviewer rule; it may exceed current eligibility and keep the deployment held; policy changes increment PolicyRevision.
- Deletion: atomically remove active configuration and scoped values. Retain deployment and audit history. Pending attempts for a deleted environment are denied on next evaluation.

## ActionEnvironmentReviewer

One configured reviewer principal for an environment.

- Fields: ID, EnvironmentID, SubjectType (user or team), SubjectID.
- Uniqueness: EnvironmentID, SubjectType, SubjectID.
- Relationships: many-to-one with ActionEnvironment.
- Validation: subject must exist and be in the repository’s owner context; approval eligibility additionally requires current repository write access. One person counts once even if eligible through several teams.

## ActionEnvironmentRefRule

One allowed branch or tag pattern.

- Fields: ID, EnvironmentID, RefType (branch or tag), Pattern.
- Uniqueness: EnvironmentID, RefType, Pattern.
- Relationships: many-to-one with ActionEnvironment.
- Validation: non-empty pattern compiled using Gitea’s glob rules. An empty rule set allows all refs. Branch and tag refs are evaluated separately.

## ActionEnvironmentSecret

Encrypted secret value scoped to one environment.

- Fields: ID, RepoID, EnvironmentID, Name, EncryptedData, Description, CreatedUnix, UpdatedUnix.
- Uniqueness: EnvironmentID and normalized Name.
- Relationships: many-to-one with ActionEnvironment.
- Validation: existing Actions secret name and length rules. API and web read responses expose name and timestamps only. Secret plaintext is only returned to the runner after every gate and existing Actions authorization check succeeds.

## ActionEnvironmentVariable

Plain-text Actions variable scoped to one environment.

- Fields: ID, RepoID, EnvironmentID, Name, Data, Description, CreatedUnix, UpdatedUnix.
- Uniqueness: EnvironmentID and normalized Name.
- Relationships: many-to-one with ActionEnvironment.
- Validation: existing Actions variable name, value, and description length rules. Environment values override same-named existing Actions variables only for the targeting job.

## ActionRunJob target extension

Persist EnvironmentName on the existing Actions job record. The parser accepts the workflow job environment as a string or an object containing name. Evaluate supported Actions expressions in the environment name before gate lookup, then persist the resolved name. Empty means the job has no deployment environment and follows the current Actions path. Add a non-runnable environment-wait job status so held jobs do not remain in runner polling; when a review completes or a wait expires, re-evaluate gates and return a ready job to the existing runner queue. The field is copied through matrix expansion and retries with the job definition.

## ActionEnvironmentDeployment

A durable deployment attempt for one environment-targeting Actions job attempt.

- Fields: ID, RepoID, EnvironmentID, EnvironmentNameSnapshot, RunID, RunAttemptID, RunJobID, WorkflowID, CommitSHA, FullRef, RefType, RefName, InitiatorID, PolicyRevision, WaitStartedUnix, WaitUntilUnix, State, Result, CreatedUnix, UpdatedUnix, CompletedUnix, ReusedFromDeploymentID.
- States: pending, ready, rejected, denied, running, succeeded, failed, cancelled.
- Relationships: one repository, environment while it exists, workflow run/job attempt, initiating actor; many review decisions.
- Validation and transitions:
  - Pending remains undispatchable until every current gate passes.
  - Rejected or denied attempts never create a runner task or receive environment values.
  - A ready attempt is dispatchable; it enters ready only when ref, review, timer, feature, environment, and Actions authorization checks all pass.
  - Running ends as succeeded, failed, or cancelled from the associated job result.
  - The row snapshots environment name and commit so audit history remains meaningful after environment deletion.
  - A retry reuses approvals and elapsed wait only when run/job identity, commit, environment, and policy revision match. Otherwise create a new attempt.

## ActionEnvironmentReview

One reviewer’s immutable approval or rejection of one deployment attempt.

- Fields: ID, DeploymentID, ActorID, Decision, Comment, CreatedUnix.
- Uniqueness: DeploymentID and ActorID.
- Relationships: many-to-one with ActionEnvironmentDeployment and one reviewer user.
- Validation: decision is approved or rejected; actor must be a currently configured eligible reviewer with repository write access; actor must differ from InitiatorID. Eligibility is checked again when computing quorum. A rejection by an eligible reviewer stops the attempt. The row remains in history even if reviewer eligibility later changes.

## Environment audit integrity state

Extend the existing repository audit events with environment action identifiers and integrity metadata. Add a repository-keyed state row holding the next sequence, current digest, and HMAC signature.

- Each environment event records sequence, previous digest, and event digest over canonical immutable event fields.
- Update the event and signed head in one database transaction.
- Preserve environment event rows from age-based audit cleanup.
- Verification checks sequence continuity, event hashes, and the signed head. Secret plaintext is never included.
- The signed head detects record changes or truncation while the head remains intact. A database and server-signing-key administrator remains within the trusted computing boundary for this release.

## Important relationships

- Repository 1:N ActionEnvironment.
- ActionEnvironment 1:N reviewer principals, ref rules, secrets, variables, and deployment attempts.
- ActionRunJob 1:0..1 active deployment attempt per run attempt.
- ActionEnvironmentDeployment 1:N ActionEnvironmentReview.
- Repository 1:1 environment audit integrity state; repository audit events remain in the existing audit event stream.
