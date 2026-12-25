# Proposed interfaces

## Actions and web

Accept a job declaration such as `environment: production` or `environment: {name: staging}`. Resolve once per executing job. Only that task sees target secrets and variables over repository and organization defaults. Use the runner secret channel for masking. No runner protocol change.

Settings → Environments is admin-only and hidden when disabled. Provide target CRUD, write-only secret replacement/removal, readable variables and rule editors. Show inherited policy read-only to repository administrators in 1.29. Run readers see awaiting_approval, elapsed time and remaining gates. Authorized review views show repository, target, SHA, full ref, workflow revision, requester, retry actor, baseline and comparison or explicit first-deployment/unavailable notice. Eligible people can approve or reject. Show cancellation and retry according to existing run permissions. Confirm selected batch rows with the same evidence and return one result per row. Use CSRF-protected web mutations.

## REST v1

Below routes are relative to `/api/v1/repos/{owner}/{repo}/actions`. Require existing repository token scopes and Actions access plus the indicated current permissions. Apply normal pagination. Use stable numeric IDs. Never accept actor identity from payloads.

| Method and path | Input and result |
|---|---|
| GET /environments and /environments/{id} | Authorized readers get visible ID, name, display_url and inherited flag. Admins also get generation and rules. |
| POST /environments, PATCH or DELETE /environments/{id} | Admin creates with name and optional display_url, updates supplied fields or deletes. Return 201, 200 or 204 respectively. |
| GET or PUT /environments/{id}/rules | Admin reads or replaces wait_seconds, sources array of type/pattern pairs, reviewer user_ids/team_ids, minimum and review_enabled. |
| GET /environments/{id}/secrets or /variables beneath the same target | Admin lists names only for secrets and name/value pairs for variables. |
| PUT or DELETE /environments/{id}/{secrets,variables}/{name} | Admin upserts with value or removes, returning 204. Never echo secret input in errors. |
| GET /deployments/pending and /deployments/{attempt}/review | Filter to eligible reviewers and administrators. Return review evidence, immutable attempt binding, outstanding gates, deadline and evidence revision. |
| POST /deployments/{attempt}/decisions | Eligible human submits decision approve or reject, evidence revision and optional reason. Return updated state and remaining gates. Batch UI submits independently. |
| GET /deployments (1.29) | Paginated repository history with target, SHA, approvers, timestamps, wait duration, waivers and result. Apply review-detail restrictions. |

Require current generation on configuration edits. Bind evidence revision to the immutable proposal and policy, allowing concurrent distinct votes. Return 401 for missing authentication, 403 for insufficient permission, 404 for hidden, disabled or foreign resources, 409 for collisions, duplicate, stale or terminal decisions, 422 for invalid fields and 503 for unavailable mandatory evidence. Document routes in Swagger.

## Audit

Filter by `actions:environment` with existing audit scope checks. Emit creation, edit, deletion, grant, value-name change, request, hold, each gate request/result, invalidation, failed delivery, invalid callback, waiver, clearance, start and terminal events. Include UTC time, actor, owner, target ID/name, action, outcome and reason. Include all deployment binding fields from [data model](../data-model.md), rules and waived conditions, explicitly null when inapplicable. Exclude values, credentials and raw payloads. Provide an operator verification command `gitea actions verify-environment-audit` returning zero only for complete verified streams and identifying failing scope and sequence otherwise.

## 1.29 extensions

Organization settings manage grants and shared policy for org admins only. Check current membership of the repository in the owning organization on every use. Repository endpoints cannot modify shared configuration or enumerate shared values.

POST JSON to the approved HTTPS service with request ID, repository, run, job, attempt, target, SHA and actor. Enforce instance outbound policy at connection time and on every redirect, refusing cross-origin forwarding. Retry transient failures with backoff using the same request ID. Accept POST at `/api/v1/actions/environment-decisions/{request_id}` with attempt ID, decision and reason. Verify a per-service HMAC-SHA256 signature over request ID, timestamp and raw body with constant-time comparison and five-minute freshness. Match stored service, generation and pending attempt, consume atomically and audit failures. Return 204 once, 401 for invalid authentication and 409 for stale or repeated authenticated responses.

Instance-admin web confirmation posts one attempt ID, current version, exact outstanding gate set and nonblank incident reason. Refuse changed state. Record only review, timer and external waivers before normal eligibility checks. No rejection or trust bypass.
