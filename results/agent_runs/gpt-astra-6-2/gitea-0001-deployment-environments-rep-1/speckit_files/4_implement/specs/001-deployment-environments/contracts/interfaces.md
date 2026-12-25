# Deployment environment interfaces

These are proposed implementation contracts for the indicated milestones. All paths below are relative to `/api/v1`. Use JSON, Gitea's existing API authentication, token scope checks, repository visibility and Actions unit checks. Authorized web sessions submit mutations with CSRF protection. List endpoints accept `page` and `limit` and set `X-Total-Count`. Disabling environments hides management and prevents new reviews and releases. Authorized historical reads and audit searches remain available.

## Repository settings and review (1.28)

Let `R` denote `/repos/{owner}/{repo}`, `E` denote `R/environments/{environment_id}` and `D` denote `R/actions/runs/{run_id}/deployments/{attempt_id}`. Path IDs refer to persisted resources. Every lookup checks the full parent scope, including the job's run and repository.

| Operation | Input and result | Access |
| --- | --- | --- |
| GET / POST `R/environments` | List summaries (200), or create (201) with name, optional URL and rules | Actions reader for summaries, repository administrator for creation |
| GET / PATCH / DELETE `E` | Read detail (200), edit specified configuration (200), or delete (204). Detail includes policy revision. | Repository administrator for configuration, including rules |
| GET / PUT / DELETE `E/rules` | Return policy (200), replace the complete rule set (204) or clear it (204). Native fields are required approval count, user/team IDs, wait minutes and typed branch/tag exact names or glob patterns. | Repository administrator |
| GET `E/secrets`, PUT / DELETE `E/secrets/{name}` | List names only (200), set from a write-only value (204), or remove (204) | Repository administrator |
| GET `E/variables`, PUT / DELETE `E/variables/{name}` | List names and values (200), set a value (204), or remove (204) | Repository administrator |
| GET `E/pending` or `R/environments/pending` | Paginated held attempts for one target or the repository, with links to inspect each (200) | Actions reader |
| GET `D` | Return the inspection record below (200) | Actions and code reader |
| POST `D/reviews` | Submit `decision` (approve or reject) with inspected identity and policy revision. Return the recorded decision and current per-attempt outcome (201, or 200 for an identical replay). | Authenticated designated reviewer with write access |
| POST `D/redeploy` | Request the previous successful revision again (201). Return the new attempt identity or new run/job link while dependencies resolve. | Current authorized writer, subject to all deployment checks |

Invalid inputs receive 422, missing credentials 401, insufficient authority on a visible resource 403, unavailable or concealed resources 404, and stale revisions, conflicting names or incompatible transitions 409. Secret responses, diagnostics and payload logging must exclude secret values. The existing run-level fork approval endpoint retains its CI semantics.

The inspection record identifies repository, target, run, job, deployment attempt, immutable workflow path/revision, commit, ref type and full ref name, original initiator, retry requester and policy revision. Include pending requirements, distinct eligible votes, hold start, deadline, close time and reason, comparison base SHA and compare link. Show an explicit first-deployment indication when no previous successful attempt exists. A submission carries the inspected IDs, workflow revision, commit and policy revision. Resolve actors and eligibility on the server. A review of a superseded attempt or stale policy requires a new inspection.

Repository **Settings → Environments** manages definitions and values. The Actions run's job panel displays its individual hold, comparison, elapsed wait and remaining requirements. Send the review-due notification after the hold commits to distinct eligible recipients, with a deep link to that attempt. On the environment review page, opening a row exposes its inspection details. Selecting inspected rows freezes their identities. Submit one review per selected row and display each result, including any conflict. Newly arrived rows start unselected.

## Organization governance and external services (1.29)

Organization owners manage shared definitions through the same settings operations under `/orgs/{org}/environments`. PUT or DELETE `/orgs/{org}/environments/{id}/repositories/{repo_id}` grants or removes access to a member repository (204). Expose shared definitions read-only in designated repositories and identify their owning organization. Reject local operations that would replace the authoritative shared target.

GET `E/deployments` returns paginated history to callers with repository visibility and audit access. Include exact revision, reviewers and decisions, override actor and reason, waived rules, hold duration and final outcome. Historical audit queries continue to work by recorded environment identity after deletion.

Send HTTPS POST to the configured gate with request ID, expiry, gate ID, repository, environment, initiating actor, run, job, attempt, workflow revision, commit and callback path. Enforce instance outbound destination policy, rejecting redirects. A successful delivery acknowledges transport only. Record delivery failure or expiry as a visible hold reason. Repeated delivery uses the same outstanding request identity. No workflow values or callback credential travel in the outbound payload.

The service POSTs to `D/external-gates/{request_id}/decision` over HTTPS. Authenticate its distinct configured bearer credential against the stored digest and bind the credential to the expected gate. Require the same attempt identity and one of approve/reject. Consume the live unexpired request once, with its decision, in the transition transaction. Return 204 on acceptance or identical authenticated replay. Conflicting, stale or expired requests return 409 and cannot release the job. Wrong credentials receive 401 and cross-scope resources are concealed. Approval clears only the external requirement. Rejection closes the attempt.

POST `D/override` requires an authenticated instance administrator, the inspected identity and policy revision, explicit confirmation and a nonempty reason. Recheck source, write authority, typed ref and pending state. Record exactly the waived discretionary gates and the administrator before making the job eligible. Return 201 with the decision, or 409 if the attempt has changed.

## Audit access

Extend the existing authorized audit-log views with the `actions:environment` filter. Configuration entries display actor, scope, target, action, time and outcome with deployment revision explicitly inapplicable. Deployment entries additionally identify workflow, commit, run, job and attempt. Include failed and ungated outcomes, eligibility changes affecting prior votes, external decisions and override details. History and audit output omit all scoped values and service credentials. See [data model](../data-model.md).
