# Workflow and runner contract

## Job declaration

A job requests a field in its own environment, a step environment, or a step action input. For example, the following fragment belongs in a dispatch or reusable workflow with a declared string input named `service`.

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    env:
      DEPLOY_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}
    steps:
      - run: ./deploy
```

`secrets.ext(connection, path, key)` requests the selected string field. `secrets.extToken(connection, path, key)` requests a tool credential for the same single field. Both expressions occupy the whole YAML scalar and take three single-quoted strings. Only the path permits embedded `${{ inputs.NAME }}` segments. The issuer denies direct access unless it can enforce the exact resource, field and job lifetime. Ordinary stored secrets keep their existing syntax.

Parse structured workflow YAML before generic expression evaluation. Recognize balanced outer delimiters and quoted arguments, including the nested input expression. Reject malformed calls, unsupported placements, missing inputs, non-string fields, ambiguous aliases and empty selectors with a location and a fixed reason. Never interpolate a resolved value into shell source, persisted YAML or an error. Use `services/actions/helper.go`'s job-specific dispatch/call input resolution. Treat each substituted input as one literal path segment. Reject separators, traversal segments, escapes and control characters in that input. Validate the fully expanded provider resource once, then compare that same identifier and literal key to current exact grants. Accept the provider's canonical full resource form, including a full Secrets Manager ARN. Resolve all grants before issuing any provider reads.

## Provenance and environment

The acting repository is the originating run repository. Capture immutable event origin, run commit, PR head and base repository IDs and the resolved reusable workflow source chain when emitting a job. Deny a fork PR, including a fork-triggered `pull_request_target`, even on base-repository code paths. A caller cannot upgrade trust by invoking a reusable workflow, approving a run, changing the rerun actor, or supplying an input. For linked upstream runs, carry the original trust decision. Deny an unverifiable origin, including a historical job with insufficient evidence. Use `IsForkPullRequest` as a denial signal and check original server-recorded event provenance. Existing pull-request-target exceptions for ordinary permissions do not apply here.

For this release accept a literal job environment name (or a literal `environment.name`), or the explicit no-environment identity when omitted. Before runner assignment, hold each trusted external job with a named environment until an organization owner approves that exact pending deployment through organization settings or the management API. Bind the decision to organization, repository, attempt, job, environment and workflow commit. Approval releases only that hold. Re-evaluate normal scheduling constraints, authorization and grant scope at dispatch. A rerun needs its own approval. Job-level names derived from user inputs cannot select an identity.

## Assignment and delivery

1. On expansion, extract request descriptors for the individual executable job. Preserve reference templates and field names only. Reserve collision-free internal secret aliases after checking workflow and stored secret names case-insensitively. Reject collisions including user references to the reserved namespace. Leave stored job payloads free of provider material.
2. Negotiate a proposed `external-secrets-v1` runner capability via `DeclareRequest.GetCapabilities()`. Record support alongside `HasCancellingSupport` and require both when matching external jobs in `CreateTaskForRunner`. Expose the capability requirement when a job is waiting for a compatible runner. This requires a companion runner release. An older runner can still claim ordinary jobs.
3. In `services/actions/task.go`, after the claim transaction commits, prepare the complete payload for the assigned runner. Confirm feature enablement, active task, current grants and original trust. Scope the backend identity to the verified repository and approved environment. Use an attempt-private resolution context and obtain the current value or an authoritatively validated hit. A second resolution in the same attempt rechecks the backend even inside the configured lifetime. A job consumes its startup snapshot until it requests another delivery.
4. Finish all references before returning the task. Recheck that the claim remains active and the policy generation has not changed before delivery. Rewrite references only in the in-memory runner workflow to standard secret aliases. Put their values or scoped tool tokens in the existing `runnerv1.Task.Secrets` map over the authenticated TLS runner connection. Include only safe control metadata (e.g. the required-lease use deadline) in the per-task context. Strip request and response bodies from traces. Do not add a workflow-callable provider lookup endpoint.
5. Roll back provisional leases on any partial failure or abandoned claim. A permanent denial or unavailable required value sets the job to a sanitized credential failure and propagates terminal state through normal status and dependency handling. Do not route it through the ordinary payload-build error that requeues the job indefinitely. Loss of the response after assignment follows the lost-runner cleanup path. A retry obtains a new task and fresh authority.

## Runner behavior and termination

Before evaluating a step, the capable runner registers every delivered field and tool token for masking. Apply the masks to diagnostics, log upload, job outputs and step summaries before transmission. Drop outputs whose key or value contains secret material and suppress affected summaries if safe redaction is impossible. Never echo raw provider errors or the secret map. Gitea renders its reference summary from authorized server audit metadata. A trusted workflow is responsible for files it chooses to publish.

For required dynamic credentials, start a local fail-closed watchdog before any step and tie its deadline to the earlier of backend lease expiry and the server's short use window. Use ongoing authenticated `UpdateTask` heartbeats, with a negotiated response header carrying the next deadline, bound to the current task/runner. Extend only after the server confirms current authorization, job liveness and adequate lease validity. Stop the job's processes on a credential-failure response or deadline expiration, including during a network partition. Fixed reason codes distinguish credential failure from user cancellation. A server-side status change alone cannot stop a disconnected worker.

Stop renewals and initiate idempotent release on completion, cancellation, claim abandonment, disabled policy or runner timeout. Coordinate release with task terminal transitions and the existing cleanup worker, including retries after process restarts. Reconcile outstanding handles until revoked or authoritatively expired. Immediate backend-enforced job-end revocation is a separate prerequisite for tool credentials; a runner watchdog alone cannot provide it.
