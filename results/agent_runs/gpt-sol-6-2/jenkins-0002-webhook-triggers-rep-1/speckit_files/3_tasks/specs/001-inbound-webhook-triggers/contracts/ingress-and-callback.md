# Ingress and Callback Contract

## Inbound delivery

Send POST to the Jenkins-context-relative `/webhook/<hook-id>/`. Use the [preset header and field table](../spec.md#requirements-mandatory). Accept UTF-8 JSON and, for GitHub, form-encoded requests with one `payload` field containing JSON. GitHub, Bitbucket Cloud and Generic signatures use `sha256=<hex HMAC-SHA256>` over the exact incoming body bytes. GitLab compares `X-Gitlab-Token` against the configured token. Compare credential bytes in constant time and reject ambiguous repeated credential or identifier headers. Record the servlet remote address.

A nonempty raw query requires `X-Jenkins-Query-Signature: sha256=<hex HMAC-SHA256>` using the same hook secret. The signed bytes are the UTF-8 encoding of these five LF-separated lines, with no trailing LF:

1. Literal `jenkins-webhook-query-v1`
2. Hook ID
3. Provider delivery ID or empty string
4. Lowercase hexadecimal SHA-256 digest of the exact body bytes
5. Raw query string without the leading question mark

Decode UTF-8 query values only after verification, using form URL encoding and last occurrence wins. Reject malformed encodings. Accept ordinary parameter names and reserve `callback_url` for callbacks. Bound mapped values to 4 KiB of UTF-8 at a code point boundary. Event selections are exact and case-sensitive, with an empty selection accepting all. Ref globs are case-sensitive and match the whole ref, with `*` matching within a segment, `**` crossing segments and `?` matching one non-slash character. Missing refs fail configured ref filters. Mapping paths accept root, dot properties, bracket-quoted properties and nonnegative array indexes. Missing or null values leave defaults in place. Use JSON text for composites and plain text for scalars.

| Status | Outcome |
| --- | --- |
| 202 | JSON `{"delivery":"<id>"}` after durable admission or recording a duplicate or disabled attempt. Filtering and target results are visible in history. |
| 400 | Malformed authenticated input |
| 403 | Missing or invalid authentication or missing or invalid query signature |
| 404 | Unknown hook or globally disabled endpoint |
| 405 | Method other than POST |
| 413 | Body exceeds 5 MiB |
| 415 | Authenticated request uses an unsupported media type |
| 503 | New work could not be durably accepted or pending work has reached 10,000. The ID remains eligible for retry. |

Resolve route and enforce body size first, then authenticate, validate format and serialize the ID claim. For already claimed IDs record duplicate even when new work is at capacity. For a first valid disabled delivery record disabled without reserving a worker. Error bodies omit credentials and payload content.

## Preset mapping defaults

Offer these editable defaults. Absent paths leave job defaults in effect, including for event families with different payload shapes.

| Preset | BRANCH | GIT_SHA | SENDER |
| --- | --- | --- | --- |
| GitHub | `$.ref` | `$.after` | `$.sender.login` |
| GitLab | `$.object_attributes.target_branch` | `$.checkout_sha` | `$.user_username` |
| Bitbucket Cloud | `$.push.changes[0].new.name` | `$.push.changes[0].new.target.hash` | `$.actor.display_name` |
| Generic | `$.ref` | `$.sha` | `$.sender` |

## Outbound result

After all scheduled targets are terminal, POST JSON with `hook` (hook ID), `delivery` (public delivery ID), `builds` (ordered entries with `job`, `number`, `result`, `url`) and `result` (least successful result by Jenkins ordering). A pre-start cancellation yields ABORTED with null number and URL. A delivery with zero scheduled targets sends nothing. Select the first nonblank callback from signed query, mapping and hook setting. Generic offers `$.callback_url` as the default reserved mapping.

Require a matched admin-approved HTTPS origin and normalized path scope. Reject userinfo, fragments and ambiguous paths. Check each resolved redirect URI against current approval before sending and after any retry delay. Use normal TLS certificate and host verification, the configured Jenkins proxy and no automatic redirect following. Follow only 307 and 308, with at most five hops. Approval trusts the approved authority and its DNS and configured proxy route. Deployments that require IP controls enforce them on the network route that resolves and connects to the destination.

Treat 2xx as success. Retry 5xx, connection failures and timeout after 1, 2 and 4 seconds, at most four attempts including the initial request. Use the configured timeout as a deadline for the full attempt including redirects and body reading. Other terminal HTTP statuses and policy blocks stop retries. Record status when available and latency. Retain up to 4 KiB of sanitized text only under an explicit response-disclosure rule. Retry uses the same payload and delivery ID. Receivers should deduplicate by hook and delivery because a timeout can follow remote receipt.
