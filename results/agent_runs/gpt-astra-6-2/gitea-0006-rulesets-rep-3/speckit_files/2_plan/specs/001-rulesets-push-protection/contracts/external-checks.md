# External check service protocol

Each repository registration has a stable ID, service revision, URL and confidential shared secret. For an inherited requirement, an organization owner approves the registration and revision for that repository. A replacement service requires a new approval. Administrative test and live requests share encoding, authentication and outbound network policy.

## Delivery

Send a JSON POST on each targeted push and pull-request head update. Evaluate the PR against its target policy and send the actual proposed head from the source, including for fork PRs. Distinguish testing with a sample event. Multiple policies selecting the same registration for the same event can share one delivery. A durable delivery ID survives retries.

```json
{
  "delivery_id": "42",
  "event": "pull_request_head",
  "check_id": 7,
  "service_revision": 1,
  "repository": {"id": 12, "full_name": "team/service"},
  "ref": "refs/heads/main",
  "previous_commit": "1111111111111111111111111111111111111111",
  "proposed_commit": "2222222222222222222222222222222222222222",
  "pull_request": {"index": 3, "head_repository_id": 12, "head_ref": "refs/heads/proposal"},
  "pusher": {"type": "user", "id": 5, "login": "contributor"}
}
```

Event values are `push`, `pull_request_head` and `test`. Use a null pull_request for non-PR events and null for an absent old or new commit at ref creation or deletion. A deletion has no proposed commit on which to publish a status. Sign the exact payload bytes with the shared secret using HMAC-SHA256. Send lowercase hexadecimal in `X-Gitea-Signature`, following Gitea webhook conventions. Never send raw credentials, found secrets or commit contents in the payload.

Use the instance webhook outbound/proxy policy for every destination and actual connection. Permit authorized internal services through that policy. Follow at most five permitted redirects, preserving authenticated POST only within the approved service origin. Fail a redirect that changes origin, downgrades TLS or cannot preserve the request. Apply the configured deadline (default ten seconds per attempt, including redirects). Queue live delivery independently of ref processing. For transient connection/timeout errors, 429 and 5xx, retry at most three times after the initial attempt with increasing delays. Tests use the same limits. Do not retry terminal policy or schema errors.

## Result

A successful HTTP response uses 2xx and JSON. Require a recognized state, accept an optional public description and HTTP(S) details URL, and validate field types. For example:

```json
{"state":"success","description":"Release policy passed","details_url":"https://policy.example/checks/42"}
```

States are `pending`, `success` and `failure`. Persist pending while awaiting delivery or asynchronous completion. A pending service may POST a completion to `/api/v1/repos/{owner}/{repo}/ruleset-checks/{check_id}/deliveries/{delivery_id}/result`. Include delivery_id, check_id, service_revision, proposed_commit, state and optional public description/details_url in the signed JSON. Verify the same signature format with the registration secret, compare in constant time and require agreement with the route and stored open delivery. Identical final retries are idempotent (200). Reject conflicting terminal results, obsolete deliveries or revisions (409) and invalid authentication (401). Test deliveries cannot complete live checks.

Persist the decision under repository, registration, revision, event and proposed head. Publish a `ruleset/<name>` commit status on the proposed commit and use the stored service decision for merge checks. The latest applicable delivery must succeed for the selected source and exact PR head. A generic commit status with that label, a result for the previous head, and a result from a deleted registration cannot satisfy it. Missing, pending, invalid and failed results block merges under Active enforcement. Record an Evaluate failure in Insights.

## Diagnostics

For a test, expose the remote HTTP status and at most the first 4 KiB of safe textual response to the requesting admin. Escape text, discard binary/control content, redact credentials and suppress response headers. Bound reading before parsing. Return a categorized transport diagnostic when no HTTP response exists.

An unsuccessful HTTP response, invalid payload or exhausted transient failure yields failure. Publish up to the first 1 KiB of sanitized diagnostic in PR checks and Insights. Accept only explicitly public, validated description text from a structured result, redact known secrets and render as plain text. For an unstructured or malformed response generate a safe diagnostic such as `HTTP 502: invalid JSON response`. Do not treat arbitrary response text, stack traces, internal URLs, headers or echoed signed payloads as public diagnostics. Accept reader-facing links only when safe for publication, without credentials or sensitive query parameters. Keep confidential service output, test previews, signatures and shared secrets out of shared statuses, notifications and logs.
