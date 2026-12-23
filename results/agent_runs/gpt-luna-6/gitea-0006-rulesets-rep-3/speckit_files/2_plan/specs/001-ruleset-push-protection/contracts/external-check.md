# External Check Contract

Gitea sends a `POST` request to the configured service when a targeted ref is pushed or a pull-request head changes. Calls run asynchronously after the local ref update and use the configured instance outbound egress policy.

## Request body

The JSON body contains:

```json
{
  "repository": {
    "owner": "acme",
    "name": "service",
    "full_name": "acme/service"
  },
  "ref": "refs/heads/main",
  "before": "<old-object-id>",
  "after": "<new-object-id>",
  "pull_request": {
    "number": 42,
    "head_revision": "<head-object-id>"
  },
  "pusher": {
    "id": 7,
    "login": "alice"
  }
}
```

`pull_request` is omitted for a push that is not associated with a pull request. For a new ref, `before` is the repository's Git-format empty object ID. The shared secret is not included in the body.

## Authentication

Gitea computes HMAC-SHA-256 over the exact UTF-8 request body with the configured shared secret and sends it in:

```text
X-Gitea-Signature-256: sha256=<lowercase-hex-digest>
```

The service must compare the digest in constant time. The secret is encrypted at rest in Gitea and is never returned by configuration views.

## Response

A successful HTTP response returns JSON with a state and optional details:

```json
{
  "state": "success",
  "details": "Policy checks passed"
}
```

`state` is `success`, `failure`, or `pending`. Gitea records the result as commit status context `ruleset/<name>`. A non-success HTTP status, timeout, unreadable response, invalid JSON, or unsupported state is recorded as failure. A pending or failed required check prevents the pull request from merging until a successful result exists for its current head revision.

Gitea displays at most the first 1 KB of check response details. The connection-test UI shows the response status and at most the first 4 KB. The default timeout is 10 seconds; failed requests receive up to three retries after the first attempt, with backoff.

## Redirects and destination policy

The client follows at most five redirects. Each destination is checked against the instance's outbound policy, including DNS-resolved and private addresses. Internal services are supported when allowed by the operator's egress configuration. TLS certificate verification remains enabled.
