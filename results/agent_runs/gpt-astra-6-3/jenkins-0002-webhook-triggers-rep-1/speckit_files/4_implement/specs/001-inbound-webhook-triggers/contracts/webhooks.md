# Webhook interfaces

Paths are relative to the Jenkins context. Use HTTPS. Treat IDs as data and encode path segments. Never put proof in URLs.

## External submission

Only POST /webhook/{hook-id}/ bypasses login and crumbs. Match canonical paths exactly. Reject other methods with 405, unknown IDs with 404, oversized bodies with 413 and unsupported media with 415. Stream at most 5 MiB plus one detection byte. For supported envelopes check proof before decoding or checking enabled state. Missing, ambiguous or invalid proof returns 403 and records rejection. Malformed authenticated input returns 400. Accept application/json and, for GitHub only, application/x-www-form-urlencoded with one JSON payload field.

| Preset | Proof | Event | ID | Ref |
|---|---|---|---|---|
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | $.ref |
| GitLab | X-Gitlab-Token | X-Gitlab-Event | X-Gitlab-Event-UUID | $.object_attributes.target_branch for Merge Request Hook, otherwise $.ref |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | $.push.changes[0].new.name |
| Generic | X-Jenkins-Signature | $.event or trigger | X-Jenkins-Delivery | $.ref |

GitLab compares the supplied token. Others require sha256= followed by 64 hex digits of HMAC-SHA256 over untouched bytes using the UTF-8 secret. Generate missing IDs. Return 503 on persistence failure or 10,000 waiting entries. After durable acceptance return 202 with `{"delivery":"<id>"}` including duplicates and disabled submissions. No scheduling wait.

## Rules

Offer at least push, pull_request, release, workflow_dispatch for GitHub, Push Hook, Merge Request Hook, Tag Push Hook for GitLab and repo:push, pullrequest:created for Bitbucket. Generic accepts literal free text. Compare exact events and whole case-sensitive refs with * spanning slashes and ? consuming one character. Missing required refs fail. Show safe actual and expected values.

Editable BRANCH defaults to the ref path above. GIT_SHA and SENDER default respectively to $.after and $.sender.login for GitHub, $.after and $.user_username for GitLab, $.push.changes[0].new.target.hash and $.actor.display_name for Bitbucket, $.sha and $.sender for Generic. Generic also maps $.callback_url.

Paths begin with $ followed by zero or more dot identifiers, nonnegative decimal array indexes in brackets or single-quoted bracket fields. No wildcard, recursion or expressions. Missing, null and composite values leave defaults. Convert scalars to text. Query names override matching values including direct declared parameters. Reject ambiguous repeated override keys. Limit parameter text to 4096 UTF-8 bytes at a character boundary and flag truncation. Validate each job independently. Never pass callback_url to a job or silently truncate a destination.

## Job and administration surfaces

Under each job URL, webhooks/ shows owner, audit and hooks. GET webhooks/api/json returns a hooks array of id, name, preset, enabled, owner, events, refGlob and safe rule details. GET webhooks/{hook-id}/deliveries/api/json?depth=1 returns a deliveries array newest first with the reader projection in [the model](../data-model.md), including arrival key, decision, safe ordered request fields, parameters, target outcomes and callback attempts. Require Item/Read and filter target names, reasons and links by current visibility. Use ordered name/value arrays for repeated fields.

Use crumb-protected POSTs with normal Jenkins authentication rules for create, edit, enable, disable, rotate, takeOwnership, delete and convert under webhooks/ (existing hook operations under its ID). Require Item/Configure plus editor Build on added or changed execution scope, including all affected jobs for shared rule changes. Reject stale revisions with 409 and invalid fields with 400. Return generated secret once on create or rotate with no-store. Accept an explicit GitLab token. Conversion reuses the legacy secret without echoing it.

POST webhooks/{hook-id}/deliveries/{arrival-key}/redeliver returns the new 202 receipt. Require authenticated original and requester Read and Build on source and every intended target. Refuse denied requests with 403, invisible records with 404 and conflicting IDs with 409. Reapply current policy and link requester and parent. CLI uses the same service and nonzero exit on failure.

```text
list-webhooks <job>
create-webhook <job> --preset … --name …
delete-webhook <job> <hook-id>
redeliver-webhook <job> <delivery-id>
```

List safe summaries, print created URL and secret once, confirm deletion or print replay ID. Default creation to enabled and the first listed event (Generic trigger). Refuse multiple matching arrivals across or within hooks. Manage Jenkins → System → Webhooks requires Overall/Administer on display and save.

## Callback

Select query callback_url, then mapping, then configuration. Reject invalid or unapproved selection without fallback. POST application/json with a stable payload across attempts.

```json
{"hook":"h","delivery":"d","builds":[{"job":"team/service","number":7,"result":"FAILURE","url":"https://ci.example/job/team/job/service/7/"}],"result":"FAILURE"}
```

Use configured Jenkins root URL. Require approved HTTPS host, port and normalized path boundary, no userinfo or fragments. Resolve relative redirects and recheck every hop, retaining POST and limiting to five hops. Send no inbound headers. Apply a 10 second default deadline including response reading. Treat 2xx as success. Retry connection failures, timeouts and 5xx after 1, 5 and 30 seconds. Other failures terminate. Capture at most 4096 safe response bytes per attempt. Receivers should deduplicate by hook and delivery because a lost acknowledgement can cause retransmission.
