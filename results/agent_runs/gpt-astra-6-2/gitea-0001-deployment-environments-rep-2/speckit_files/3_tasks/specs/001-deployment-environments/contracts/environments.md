# Repository environments and deployment reviews

## HTTP conventions

The paths below are relative to `/api/v1/repos/{owner}/{repo}`. JSON documents use snake_case keys, UTC RFC 3339 timestamps and stable numeric database IDs. In the API, `run` is the Actions run ID. The web run URL uses its repository-local run index. A deployment attempt ID identifies exactly one job execution, including a matrix expansion or retry.

Apply token scope, repository visibility and Actions-unit checks before resolving child resources. Use the existing Gitea API error envelope. Return 401 for missing required authentication, 403 for a visible resource the caller cannot operate on, 404 for an invisible or unrelated resource, 409 for stale state or a name collision, and 422 for invalid fields. When the instance setting is off, environment routes return 404. Historical audit evidence remains accessible under its existing permissions.

## Workflow declaration · 1.28

A concrete workflow job requests a target with a literal scalar such as `environment: production`. Resolve the name case-insensitively in the calling repository's authorized scope. Preserve the declaration when expanding matrix jobs and parsing called workflows. Reject empty names, unsupported mappings and unresolved expressions with a job diagnostic before queueing. A workflow cannot create a target by naming it. The deployment URL comes from the environment definition.

## Definitions and values · 1.28

| Method and path | Request | Success |
| --- | --- | --- |
| POST `/environments` | Name, optional deployment URL and rules | 201 with definition |
| GET `/environments` | Standard list pagination | 200 with definitions |
| GET, PATCH, DELETE `/environments/{id}` | PATCH accepts changed name, URL or replacement rules with the expected policy revision | 200 with definition, or 204 on deletion |
| GET `/environments/{id}/secrets` | Standard list pagination | 200 with names, descriptions and creation times |
| PUT, DELETE `/environments/{id}/secrets/{name}` | PUT accepts the existing secret input fields `data` and optional `description` | 201 on creation, 204 on replacement or removal |
| GET `/environments/{id}/variables` | Standard list pagination | 200 with variables |
| GET, POST, PUT, DELETE `/environments/{id}/variables/{name}` | POST or PUT takes `value` and optional `description` | 200 for read, 201 on creation, 204 on replacement or removal |

Repository administrators manage local definitions and values. A definition exposes its ID, owning scope, name, URL, policy revision and rules. Rules contain typed branch/tag patterns, a wait duration, designated user and team IDs, and quorum (positive, default one when review is enabled). Reject invalid patterns and out-of-scope team IDs. A deployment URL is a display link restricted to HTTP(S). Secret reads and mutation responses never return plaintext or ciphertext. Review and history responses omit secret and variable values.

## Attempts and decisions · 1.28

| Method and path | Access and result |
| --- | --- |
| GET `/environments/{id}/pending` | Paginated pending attempts visible to an Actions reader in this repository |
| GET `/actions/runs/{run}/deployments/{attempt_id}` | Current evidence and outstanding conditions for one repository/run-bound attempt |
| POST `/actions/runs/{run}/deployments/{attempt_id}/decision` | A designated, currently eligible Actions writer submits a review and receives 200 with the updated attempt |
| POST `/actions/runs/{run}/jobs/{job_id}/rerun` | Existing retry entry point creates a new deployment attempt for a failed deployment job |

The review document includes immutable environment ID and name, job and workflow identity/revision, source repository and typed ref, full candidate SHA, last successful SHA and compare link (or an explicit first-deployment indication), policy revision, hold entry time, timer deadline, valid approvals and remaining quorum, outstanding gates, current state, and any terminal reason. Check code access when displaying comparisons. Never infer deployment approval from Actions' existing `/approve` workflow-run endpoint.

A decision body such as `{"decision":"approve","policy_revision":3}` binds to the selected attempt and reviewed policy. Permit `approve` and `reject` with an optional reason. Derive the voter from authenticated human identity. Check the current policy, pending state, repository write permission, designation and independence on every submission. The initiator, rerun requester and identifiable change author cannot vote. Duplicate approval by the same person never increases quorum. A stale or already terminal attempt returns 409. Persist the evidence before confirming success. A failed durable write produces a retryable error and leaves a held attempt unreleased.

## Operator and reviewer surfaces

- **Settings → Environments** lets repository administrators manage definitions, values and protection rules. Secret controls expose replacement and removal only after save.
- **Actions run view** labels a held job `awaiting_approval`, shows the reason, quorum remaining and deadline, and links to the candidate and comparison. Independent jobs keep their existing status. Show a terminal reason on source denial, rejection, deletion, or disabled protection. Offer the existing retry action on a failed deployment.
- **Environment pending page** is reachable by eligible reviewers independently of admin-only settings. Show the evidence for every selected attempt before confirmation. Start with no selections. Submit each choice through the same decision service, report a per-attempt result, and leave other rows untouched. Web mutations use existing session and CSRF protection.
- **Notifications** identify the waiting job and link eligible reviewers to its evidence. Changes in membership or permissions are checked again at decision and release.
- **Audit log** uses existing repository, organisation and site audit access and the `actions:environment` family filter. Show immutable rule snapshots, attributed decisions, gate outcomes and timestamps, and separate configuration changes from deployment events. Preserve the record when an environment disappears.
