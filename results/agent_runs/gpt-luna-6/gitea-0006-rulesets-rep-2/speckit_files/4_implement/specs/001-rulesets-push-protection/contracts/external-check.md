# External Check HTTP Contract

Gitea sends external checks a `POST` request with a JSON body and an `Authorization: Bearer <shared-secret>` header. Configured URLs must use HTTPS. Requests do not follow redirects. The secret is encrypted at rest and is not returned by Gitea's API or UI.

## Evaluation request

```json
{
  "repository": "acme/widget",
  "ref": "refs/heads/main",
  "before": "0123456789abcdef0123456789abcdef01234567",
  "after": "89abcdef0123456789abcdef0123456789abcdef",
  "actor": "alice",
  "operation": "update"
}
```

The request identifies the proposed update; it does not include source content, secret findings, or credentials. Operations are `create`, `update`, and `delete`. A connection test sends the same format with `operation` set to `test`.

## Response

Return a 2xx status and a JSON object:

```json
{
  "status": "success",
  "message": "Policy check passed"
}
```

`status` is one of `success`, `failure`, or `pending`. Only `success` with a 2xx response satisfies a required check. Pending, failure, malformed JSON, non-2xx, timeout, or unreadable responses fail an active requirement. `message` is optional and is truncated to 1 KB in evaluation details and 4 KB in a connection-test result. Gitea records the result against the proposed commit SHA.

## Timing and delivery

The instance setting supplies the timeout (default 5 seconds, maximum 30 seconds). Multiple configured checks for one update may run concurrently within this bound. A check is requested for each matching push or pull-request head update. Evaluate-mode failures are recorded and do not reject a push; active required-check failures reject it before refs move.
