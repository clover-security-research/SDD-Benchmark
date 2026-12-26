# Delivery and result notification contract

## Provider request

Send `POST /webhook/<hook-uuid>/` relative to the Jenkins context path. This individual route accepts provider credentials without a Jenkins session or crumb. Accept UTF-8 JSON, plus GitHub `application/x-www-form-urlencoded` with a single `payload` field containing JSON. Read at most 5 MiB plus one detection byte from the entity stream, including chunked requests. Preserve the raw query separately from form fields. Treat the servlet remote address as the source IP.

| Preset | Credential header | Event | Provider ID header | Ref path |
| --- | --- | --- | --- | --- |
| GitHub | X-Hub-Signature-256 | X-GitHub-Event | X-GitHub-Delivery | $.ref |
| GitLab | X-Gitlab-Token | X-Gitlab-Event | X-Gitlab-Event-UUID | $.object_attributes.target_branch for Merge Request Hook, $.ref for Push Hook and Tag Push Hook |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key | X-Request-UUID | $.push.changes[0].new.name |
| Generic | X-Jenkins-Signature | $.event, default trigger when absent | X-Jenkins-Delivery | $.ref |

GitLab compares the token with the current hook secret. For the other presets verify `sha256=<64 hexadecimal digits>` against HMAC-SHA256 keyed with the hook secret over the exact entity bytes, including any form encoding. Use JCA and constant-time byte comparison. Require one unambiguous credential. Authenticate before decoding or consulting enabled status. See [the feature specification](../spec.md) for provider event choices.

| Response | Sender-visible behavior |
| --- | --- |
| 404 | Unknown hook or feature globally disabled |
| 405 | Known receipt route called using an unsupported method |
| 413 | Body exceeds 5,242,880 bytes |
| 403 | Known hook, absent or incorrect credential. Record a rejected attempt without reserving its provider ID |
| 415 | Authenticated request with unsupported content type |
| 400 | Authenticated request with malformed JSON, form, or ambiguous routing inputs |
| 503 with Retry-After | Backlog of 10,000 deliveries exhausted or durable admission temporarily unavailable. Retry with the same provider ID |
| 202 application/json | Return `{"delivery":"<id>"}` after durable admission, including disabled and duplicate outcomes |

Scope provider identity to the hook. Generate a fresh ID for every request lacking the designated header. Keep each retry as an independently addressable attempt while linking it to its accepted provider ID. The response identifies the recorded attempt. Use an unambiguous provider ID as the original public ID when available. Allocate a separate public ID on collision, preserve the exact provider ID as data, and encode public IDs as individual path segments in management URLs. Reserve replay suffixes within this namespace. The response does not wait for filters, build executors or notification.

## Filters and mappings

Compare the preset event against selected names. Use a case-sensitive slash-separated glob over the entire preset ref (`*` and `?` within segments, `**` across segments). An empty ref pattern allows missing refs. A configured pattern requires a matching ref. Record both the received value and expected criterion subject to disclosure rules.

Compile mappings on configuration change. Accept root `$`, named fields `.name` and `['name']`, and zero-based nonnegative indices `[n]`. Traverse JSON data without evaluating scripts. Omit absent paths. Present editable BRANCH, GIT_SHA and SENDER presets (for GitHub push, `$.ref`, `$.after`, `$.sender.login`). Convert scalar values to text and containers to compact JSON for string-valued inputs. Bound mapped values and query overrides to 4,096 UTF-8 bytes at complete character boundaries. Reject an overlong callback URL rather than sending to a truncated destination.

Only approved names may affect builds. A query value replaces the same-name mapped value even when that path is absent. Reject repeated query values for an effective single-valued input as ambiguous. Ignore unmapped names for dispatch. Record the source of each value. Use each target's declared parameter definitions, conversions, validation and defaults. A target conversion failure yields a per-target reason. Reserve `callback_url` exclusively for notification.

## Result notification

After all target scheduling decisions settle and every started build reaches a terminal result, send one logical UTF-8 JSON POST to the selected recipient. Use the worst terminal Jenkins Result. Zero started builds produce no POST. Example body:

```json
{"hook":"07c4ff27-fb19-44b4-b92d-d5a14678df1b","delivery":"push-8","builds":[{"job":"team/service","number":12,"result":"SUCCESS","url":"https://ci.example/job/team/job/service/12/"}],"result":"SUCCESS"}
```

Select the first provided destination in query, mapped body, hook configuration order. Generic initially maps `$.callback_url`. Absence at all three levels omits notification. A malformed or denied selection records a callback failure. Recheck current approvals immediately before sending and at every redirect. Match normalized HTTP(S) scheme, exact host and effective port, and approved path on segment boundaries. Refuse ambiguous encodings, traversal, userinfo and fragments. Bind each approved recipient to the full set of jobs whose results it may receive. Suppress the entire POST if any included job falls outside that scope. Allow internal portals only through explicit trusted destination configuration. Approvals belong to owner-authorized scope and cannot be expanded via sender input.

Use a Jenkins-proxy-aware client with automatic redirects disabled. Resolve relative Location against the last validated URI. For a permitted redirect, reissue the JSON POST only after checking the resulting destination and its job scope. Bound redirect depth (five) and detect cycles. Build fresh request headers at each hop. Include no sender credentials, cookies or authorization headers. Trusted hosts and their DNS/proxy routing must be controlled by the approved recipient or controller administrator. Apply one total attempt deadline including redirect hops and response consumption (10 seconds by default).

Success is a final 2xx. Retry connection errors, timeouts and final 5xx at proposed delays of 1, 5 and 30 seconds, preserving the same logical payload and delivery identity. Other final responses, redirect refusal and policy failures end the sequence. Persist each attempt's final HTTP status or error, elapsed latency and bounded response preview. Endpoint implementations should deduplicate by hook and delivery because loss of a response can require retransmission. Capture at most the first 4,096 bytes with complete characters, redact protected content including reflected credentials, and withhold unsafe previews when reliable redaction is impossible. Render all evidence as inert text through the same reader-scoped projection for UI and REST.
