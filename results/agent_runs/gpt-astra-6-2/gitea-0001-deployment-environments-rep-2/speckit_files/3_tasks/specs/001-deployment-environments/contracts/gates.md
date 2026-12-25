# Shared environments and gate integrations · 1.29

## Organisation ownership and history

Organisation owners with an appropriately scoped organisation token can use `/api/v1/orgs/{org}/environments` for the same definition, rule and value operations as repository administrators. The organisation definition additionally accepts `repository_ids`, an explicit allow-list of currently owned repositories. Validate every ID on writes and check current ownership and grant on resolution and dispatch. Organisation settings expose the same list and flag existing name collisions for resolution.

Shared definitions appear read-only to designated repositories. Reject local create or rename that would shadow an authorised shared name. If a new share collides with a pre-existing local name, flag both candidates, stop new attempts for that name and block dispatch of held attempts until administrators resolve the ambiguity. Removing a grant leaves historical decisions attributable to their original repository.

`GET /api/v1/repos/{owner}/{repo}/environments/{id}/history` returns paginated history under scoped audit-view permission. Include the job, run, attempt, workflow revision, commit, environment identity, reviewer decisions and times, explicit waivers, hold interval and outcome. Keep deleted environments queryable by stable ID through authorised historical scope. Scope every result to the URL's repository, including when it references a shared environment.

## External gate

An environment policy identifies a configured service, its HTTPS destination and service credential reference. Hold one outstanding request per attempt, policy revision and gate. Deliver the following JSON envelope by POST using the instance webhook egress policy. Disallow redirects, including redirects to another permitted host. Delivery retry uses the same request ID and payload. A policy change, deployment retry or cancellation invalidates the old outstanding request.

```json
{
  "request_id": "6784d03e-6ef5-44db-ac36-213afa3f8971",
  "service_id": 4,
  "repository_id": 12,
  "environment_id": 6,
  "run_id": 91,
  "job_id": 247,
  "deployment_attempt_id": 33,
  "policy_revision": 3,
  "commit_sha": "aac3db37f590d55bbe7887913e432b28c4dccb67",
  "actor_id": 9
}
```

Keep environment secrets, workflow inputs and service credentials out of the envelope, UI and audit log. A successful delivery records receipt only. Transport failures, blocked destinations and silence keep the attempt held; surface pending delivery, delivered/awaiting reply or delivery failure with its time.

The external service posts to `/api/v1/actions/deployment-gates/{request_id}/decision` over HTTPS. Use a dedicated per-service bearer credential in the Authorization header, stored and validated using established Gitea token handling. The client supplies the request ID, service ID, deployment attempt ID, policy revision and decision (`approve` or `reject`) in JSON. Verify the authenticated service is the configured service and all identifiers match the outstanding request before recording its result. Return 200 for a recorded result or identical authenticated replay, 401 for invalid credentials, 404 for another service's request and 409 for conflicting, invalidated or stale replies. A rejection terminates only that attempt. Recheck all remaining gates before release.

## Emergency decision

An instance administrator can POST to `/api/v1/repos/{owner}/{repo}/actions/runs/{run}/deployments/{attempt_id}/waivers` with the expected policy revision, explicit outstanding gate IDs and a nonempty incident reason. Require site-admin authorization and appropriate token scope as well as repository visibility. A web confirmation displays the selected attempt, waived gates, recorded decisions and reason before submission. Return 200 with the updated attempt; return 403 for an unauthorised caller, 409 for an inactive attempt or changed revision, and 422 for an empty reason, unselected or ineligible gate. Only pending review, wait and external-approval requirements can be waived. Existing rejections are terminal. Source eligibility, current repository access, the instance feature setting and required audit durability remain mandatory. Bind the waiver to this attempt only and preserve its actor, timestamp and exact waived gate IDs alongside earlier decisions.
