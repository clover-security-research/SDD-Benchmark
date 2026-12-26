# Webhook interfaces

## Inbound

POST `/webhook/<uuid>/` relative to the controller context. Only this route bypasses login and crumb checks. Ignore session authority. Accept application/json or GitHub application/x-www-form-urlencoded with one payload field. Limit original bytes to 5 MiB. Follow the [FR-07 header and ref table](../spec.md#delivery-contract) exactly. Reject ambiguous proof headers. GitLab compares token bytes directly. Others compare decoded sha256= hex HMAC-SHA256 over unchanged bytes. Decode only after proof. Generate a UUID for absent ID.

| Status | Meaning |
|---|---|
| 202 | Durable receipt including duplicates and disabled hooks, JSON `{"delivery":"abc"}` |
| 400 | Authenticated malformed input |
| 403 | Missing or invalid proof even if disabled |
| 404 | Unknown hook or globally off |
| 405 / 415 / 413 | Wrong method / media / oversized body |
| 503 | Capacity or storage unavailable, retry with same ID |

Require exact event selection from FR-12 including Bitbucket repo:push and pullrequest:* event names selected individually. Generic defaults to trigger. Glob matches whole case-sensitive ref, with * spanning characters including slash and ? matching one character. Missing ref fails an active glob.

Accept only $, .name, [nonnegative index] and ['quoted member'] steps. Offer editable defaults:

| Preset | BRANCH | GIT_SHA | SENDER |
|---|---|---|---|
| GitHub push | $.ref | $.after | $.sender.login |
| GitLab push | $.ref | $.after | $.user_username |
| Bitbucket | $.push.changes[0].new.name | $.push.changes[0].new.target.hash | $.actor.display_name |
| Generic | $.ref | $.sha | $.sender |

Generic also maps callback_url from $.callback_url. Ignore missing/null values. Truncate mapped UTF-8 at character boundaries to 4096 bytes. Query presence overrides even for false or empty values. Reject ambiguous repeated overrides. Exclude callback_url and undeclared names. Use each job's defaults and reject invalid required inputs per target.

## Job actions

Under `job/<name>/webhooks/` use Jenkins nested job URLs. Read requires Item/Read. Show owner first, URL, settings, audit and Deliveries. Use authenticated POST with normal Jenkins CSRF enforcement for mutations. Proposed actions are create, convert and per-UUID edit, enable, disable, delete, regenerate and takeOwnership. Require Item/Configure and actor Build on affected jobs for routing/input changes including imports. Preserve owner on edits. Reject forged ownership, audit or protected secret substitutions. Generate random secrets with one-time no-store display, accept supplied GitLab tokens and never echo converted tokens.

GET `api/json` returns webhooks with id, name, preset, enabled, owner and URL. GET `<uuid>/deliveries/api/json?depth=1` returns deliveries newest first with attemptId, delivery, time, sourceIp, event, outcome, reasons, original, actor, headers, query, body, parameters, builds and callback as defined in the [model](../data-model.md). Hide unreadable targets including names in diagnostics. Mask proofs, authorization, cookies, sensitive parameters and known secrets across all fields including encoded payloads, URLs and previews. Withhold unsafe-to-mask data. Render escaped text only. Never export backing objects.

POST `<uuid>/deliveries/<attemptId>/redeliver` returns the same 202 shape. Require authenticated retained inputs, enabled hook and current actor and owner Build on primary. Check both identities for each secondary and again before start. Skip unauthorized secondaries. Return 403 for denied access, 409 for unavailable replay and explain disabled controls. Reprocess without proof under current rules as original-rN. Build cause shows hook name, delivery ID and source IP.

CLI uses the same policies and writes errors to stderr with nonzero exit:

```text
list-webhooks <job>
create-webhook <job> --preset <preset> --name <name>
delete-webhook <job> <hook-id>
redeliver-webhook <job> <delivery-id> [--hook <uuid>] [--attempt <attemptId>]
```

Create prints URL and generated secret once. Default to push equivalent or Generic trigger. Ambiguous replay requires hook and attempt selectors.

## Callback

Query callback_url wins over mapping then configured URL. Reject disallowed choices without fallback. Require exact approved HTTPS scheme, host and port, no userinfo, trusted resolution and egress controls at controller or proxy to prevent address changes reaching unapproved networks. Require explicit internal approval. Follow up to five approved 307/308 hops preserving POST within one attempt deadline. Never forward inbound credentials.

```json
{"hookId":"00000000-0000-4000-8000-000000000001","deliveryId":"abc","builds":[{"job":"api","number":7,"result":"FAILURE","url":"https://ci.example/job/api/7/"}],"result":"FAILURE"}
```

POST application/json. Only 2xx succeeds. Retry connection errors, timeouts and 5xx at most three more times per [research](../research.md). Record final latency, status or error and first 4096 bytes of response text with masking.
