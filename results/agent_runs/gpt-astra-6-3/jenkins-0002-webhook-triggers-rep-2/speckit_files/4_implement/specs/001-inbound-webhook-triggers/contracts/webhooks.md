# Webhook interfaces

## Receiver

HTTPS POST /webhook/{uuid}/ relative to context root. No login or crumb. Accept application/json or GitHub application/x-www-form-urlencoded with exactly one payload field. Limit raw bytes to 5 MiB including streamed requests. Use the [FR-05 table](../spec.md) verbatim for proof, event, delivery and ref extraction. Require a single preset proof, direct GitLab token or sha256= plus 64 hex digits over original bytes. Generate a UUID for absent IDs.

Return 202 application/json with `{"delivery":"d1"}` after durable admission, including duplicate and disabled outcomes. Unknown or globally hidden returns 404, wrong method 405, bad proof 403 with rejected receipt, malformed or insecure request 400, excessive size 413, full or unavailable store 503 with Retry-After and no reservation. Errors never echo input.

Offer all FR-08 events and Generic free text (default trigger). Match exact event then whole case-sensitive ref with * and ? spanning slashes. Missing ref fails an active filter. Editable defaults follow this table.

|Preset|BRANCH|GIT_SHA|SENDER|
|---|---|---|---|
|GitHub|$.ref|$.after|$.sender.login|
|GitLab|$.ref|$.checkout_sha|$.user_username|
|Bitbucket Cloud|$.push.changes[0].new.name|$.push.changes[0].new.target.hash|$.actor.display_name|
|Generic|$.ref|$.sha|$.sender|

For GitLab merge requests use target_branch under object_attributes for default BRANCH. Accept only root $, dot fields, nonnegative array indices and single-quoted bracket fields. Omit null/missing, stringify other JSON values, overlay unique decoded query keys, truncate to 4096 UTF-8 bytes at character boundaries. Reject duplicate query keys. Reserve callback_url, default Generic path $.callback_url.

## Job and CLI

Under each job URL, webhooks/ shows owner first, stable receiver URL, settings and audit. Item/Read permits GET webhooks/api/json (hooks array) and webhooks/{uuid}/deliveries/api/json?depth=1 (deliveries array newest first). Use explicit exported views of the [model](../data-model.md), excluding secret material, internal snapshots and inaccessible target details. Show headers, query, original body and mapped values side by side as escaped text. Mask authentication, cookies, sensitive keys, secret values and sensitive job parameters before output. Suppress unparseable sensitive content. Apply the same policy to callback excerpts, errors and logs.

Use authenticated POST with normal Jenkins crumb handling under webhooks/ for create and convert, and under webhooks/{uuid}/ for edit, enable, disable, delete, rotate and takeOwnership. Require Configure. Only create and rotate return generated plaintext once with Copy and no-store. Preserve owner on edits. Return 400 for invalid changes, 403 for denied access and 404 for invisible resources.

POST webhooks/{uuid}/deliveries/{arrivalUUID}/redeliver checks authenticated evidence, enabled hook, Read and actor Build on source and every retried target before admission. Deny the entire retry on actor permission failure. Recheck owner independently. Return 202 with fresh linked ID. Every row shows eligibility and safe denial reason. Never trust submitted evidence.

```text
list-webhooks <job>
create-webhook <job> --preset <preset> --name <name>
delete-webhook <job> <hook-id>
redeliver-webhook <job> <delivery-id>
```

Use the same services and permissions. Create enabled with preset defaults and first listed event, printing URL and generated secret once. List prints safe settings, delete succeeds silently, retry prints fresh ID. Fail with nonzero status and safe stderr on denial or ambiguity.

## Completion POST

Choose query over mapped over fallback. Invalid selected destination fails closed. Send application/json with stable Idempotency-Key equal to arrival UUID. Example body follows.

```json
{"hookId":"a9848450-739e-40da-989d-fb558b490127","deliveryId":"d1","builds":[{"job":"payments","number":42,"result":"SUCCESS","url":"https://ci.example/job/payments/42/"}],"result":"SUCCESS"}
```

Use controller root URL. Send only started or accepted targets, including cancellations. Validate each hop, prohibit credentials and fragments, limit to five approved POST-preserving redirects (307/308), never forward inbound headers. Apply one timeout per attempt including response reading. Stop on 2xx, retry connection failures, timeouts and 5xx up to three more times. Other responses are terminal. Capture at most the first 4096 bytes for sanitized display.
