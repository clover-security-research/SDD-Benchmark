# Research decisions

## Policy and prior art

**Decision.** Use the repository specification as the release contract. Adopt job-local values, typed branch/tag rules, overlapping timers and review, and one vote per eligible person. Retain the specified multi-person quorum, mandatory independence and automatic release once all gates pass.

**Rationale.** GitHub documents stage-specific secrets and ref types. GitLab counts a person once across groups. Both make the deployment the unit of review. The specification’s tracking link resolves to a high-availability discussion and supplies no feature requirements. [GitHub environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [GitLab approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/) · [Linked issue](https://github.com/go-gitea/gitea/issues/19700)

**Alternatives considered.** GitHub’s single approving reviewer does not express the required quorum. A separate manual start after approval would add an unspecified release step.

## Workflow identity and eligibility

**Decision.** Preserve the raw declaration in the typed job parser and its clone. For 1.28 accept a nonempty literal scalar. Treat object, expression and invalid targets as explicit job errors. Derive source repository and typed ref from the server’s event provenance, workflow repository/path/revision from the resolved workflow, and deployment SHA from the run. Require repository-owned trusted workflow sources throughout the call chain. Check original initiator and rerun requester for current Actions write access. Resolve the change author from trusted PR or commit metadata and verified account associations. If identity cannot establish independence, keep human approval unavailable with a reason.

**Rationale.** The typed job serialization can discard unknown YAML fields. PR target events and reusable workflows can execute code with different provenance from the workflow definition. The approval used to run fork CI proves neither provenance nor deployment authority.

**Alternatives considered.** Trusting the run repository alone or resolving mutable refs at review time would let the reviewed revision differ from the deployed change.

## Readiness and disclosure

**Decision.** Intercept every path that makes a concrete job runner-eligible, including initial insertion, dependency completion, fork-CI approval, matrix expansion, reusable workflows and reruns. Check again when claiming a task. Store review state per concrete attempt. Evaluate typed exact names and anchored globs over the entire ref name after stripping its verified heads/tags prefix. Define * as matching within one slash-separated component and ** across components. On timer expiry, restart or decision, run the same conditional release operation. Evaluate scoped values only in buildRunnerTask for the claimed job.

**Rationale.** Waiting jobs can be claimed immediately. Run-wide variable resolution feeds expressions for other jobs. Reruns create new job rows and also copy past results.

**Alternatives considered.** A run-level approval flag blocks siblings. Filtering only the runner response still permits unauthorized claims. Result-only job copies must not request another deployment.

## Storage and evidence

**Decision.** Use XORM environment-keyed value tables, existing secret encryption and name validation, and ordinary SQL transactions with conditional writes and uniqueness constraints. Extend the existing audit event family, scoped views and JSONL export. Provide a required error-returning write path for this family, independent of optional general audit output and retention. Append authenticated per-scope sequence records and keep an independent append-only checkpoint outside the application database. Use a protected instance audit key and standard library HMAC with versioned canonical encoding. Deliver checkpoints idempotently from a transactional outbox and require acknowledgment of the release sequence before runner claim. Monitor lag and verify all outstanding tails against the witness and committed outbox. Serialize checkpoint publication in sequence per scope.

**Rationale.** services/audit/event.go can skip writes and suppress insertion errors. A sequence gap detects missing interior events. A checkpoint in a different administrative boundary provides evidence of truncation, including database rollback. Preserve unacknowledged transitions as pending until witnessed. For evidence requiring immediate tail protection, reserve the event digest in the witness before acknowledging the mutation; reconcile reservations with committed or aborted transactions by stable operation ID. An unresolved reservation is visible to the auditor.

**Alternatives considered.** Ordinary Actions logs expire. Database-only hashes can be removed together with the rows they cover. Reusing owner/repository secret lookup would risk inclusion of target-only values in ordinary tasks.

## Shared policy and service decisions

**Decision.** Resolve designated organization targets first and prevent same-name local mutation from affecting inheritance. Authenticate callbacks with a dedicated configured service credential over HTTPS plus a one-use, expiring request ID bound to the deployment identity. Use instance egress policy for POST delivery and reject redirects. Retry transient delivery with the same request ID until expiry. Issue a fresh request explicitly and invalidate the earlier one. Record a sanitized delivery reason.

**Rationale.** Run IDs are visible to repository readers. A delivery acknowledgment only confirms receipt. Only the matching authenticated decision can satisfy the external gate.

**Alternatives considered.** A generic webhook response, fork approval or instance-admin approval of an entire run cannot establish an independent decision for the selected deployment.
