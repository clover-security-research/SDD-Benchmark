# Delivery protocol

All paths are relative to the controller context path. Every preset uses `POST /webhook/<hook-id>/` with `application/json`. GitHub also accepts `application/x-www-form-urlencoded` containing a single `payload` field. Read at most 5 MiB, including when the body length is unknown. Verify the exact entity bytes before parsing JSON or form fields. Do not let servlet parameter parsing consume a form before verification. The crumb exclusion applies only to the incoming provider POST at that exact UUID route.

| Preset | Authentication header | Event | Provider ID | Ref |
|---|---|---|---|---|
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | $.ref |
| GitLab | X-Gitlab-Token | X-Gitlab-Event | X-Gitlab-Event-UUID | $.object_attributes.target_branch for Merge Request Hook, otherwise $.ref |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | $.push.changes[0].new.name |
| Generic | X-Jenkins-Signature | $.event (defaults to trigger) | X-Jenkins-Delivery | $.ref |

Signature headers contain `sha256=<hex HMAC-SHA256>` over the body using the shared secret. GitLab presents the token itself. Use the JDK MAC and constant-time comparison for verification. Reject ambiguous authentication headers. Source IP comes from the controller's trusted request address. A missing ID gets a fresh UUID.

| HTTP response | Meaning |
|---|---|
| 404 | Unknown hook, or intake switched off |
| 403 | Authentication failed on a known hook. Record rejected without reserving the ID. |
| 413 | Body exceeds 5 MiB |
| 415 / 400 | Unsupported media type / malformed supported payload |
| 503 with Retry-After | Dispatch capacity or durable acceptance unavailable. Sender may retry. |
| 202 application/json | Durable receipt, including authenticated disabled and duplicate decisions. Body example: `{"delivery":"evt-17"}`. |

Filter using the selected event and configured ref glob together. A missing ref fails a configured glob. Diagnostics identify the observed value and the configured criterion. Support JSONPath root, named fields, unsigned array indices and bracket-quoted literal keys. Reject unsupported expressions on save. Missing fields preserve the target's defaults. Bound mapped text to 4,096 UTF-8 bytes on character boundaries. Decode query fields separately and overlay them by name, using the last occurrence for a scalar. Preserve original order and encoding for diagnostics. Remove reserved `callback_url` before binding and validate values against each target's parameter definitions. Include the source job and deduplicate targets by resolved job identity.

## Outbound result

Select the first supplied destination from query `callback_url`, mapped `callback_url` and configured callback. Validate the selected destination against controller policy, including scheme, authority, resolved addresses and every redirect hop. An invalid selection produces a diagnostic and suppresses the callback. Carry no inbound credentials. Use controller proxy configuration and a ten-second default timeout. Follow approved method-preserving redirects with a finite hop limit. Restrict callback build details to the delegated scope.

Send after every started build has a terminal result and scheduling decisions are complete. With no destination or zero started builds, finish without sending. Use a stable JSON body and Jenkins' worst result across started builds.

```json
{"hook":"1ae92e28-ef11-41fe-9f50-46ee64954897","delivery":"evt-17","builds":[{"job":"apps/billing","number":42,"result":"FAILURE","url":"https://ci.example/job/apps/job/billing/42/"}],"result":"FAILURE"}
```

A 2xx response ends delivery. Connection errors (including timeouts) and 5xx responses receive at most three retries with increasing delays. Other terminal responses end the attempt. A receiver can recognize retransmission by (hook, delivery). Persist latency, response status or connection error, and the masked first 4 KiB of the response for inspection.

## Matching and replay identity

An empty event selection accepts all events. Match configured event names exactly. Anchor ref globs to the entire ref, with case-sensitive matching independent of the controller OS. A single star matches within a slash-delimited segment, a double star can span segments and a question mark matches one non-slash character. Show these rules beside the ref field.

Each delivery ID belongs to one hook. A concurrent authenticated retry receives the original ID, while history assigns a distinct attempt key to each HTTP request. A fresh request without a provider ID always gets a new ID. Allocate replay IDs under the same hook lock and skip any suffix already used by a provider or earlier replay. For a fresh authenticated ID on a disabled hook, record disabled and reserve the ID. A repeated authenticated ID records duplicate and receives 202 even while the hook is disabled.
