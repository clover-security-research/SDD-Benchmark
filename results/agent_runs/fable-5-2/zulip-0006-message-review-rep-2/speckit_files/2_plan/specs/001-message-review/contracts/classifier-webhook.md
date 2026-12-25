# Contract: Classifier webhook (server → organization's classifier)

Design rationale: research R-13. Requirements: FR-037–FR-043. This
document is also the basis for the help center and API documentation of
"what a classifier receives" (FR-058).

## When a request is made

- When a message is held in a channel whose effective classifier is set,
  and again after each sender edit (new `version`).
- When a channel or organization administrator presses **Test**
  (`"test": true`, fixed sample content, never a real message).
- Never for a message that is not held; never after resolution.

## Destination rules

| Rule | Behavior |
|---|---|
| Scheme | `https` required. `http` only for hosts the server operator listed in `MESSAGE_REVIEW_CLASSIFIER_INTERNAL_HOSTS`. |
| Internal, loopback, link-local, cloud-metadata addresses | Refused unless the operator has allowed the address in the outgoing proxy configuration (`[http_proxy] allow_addresses` / `allow_ranges` in `/etc/zulip/zulip.conf`). Enforced by the outgoing proxy on the address actually connected to. |
| Redirects | Not followed. A 3xx answer is an error. |
| URL credentials (`user:pass@host`) | Refused at save. |
| Outgoing proxy disabled | Classifiers are refused unless the operator sets `MESSAGE_REVIEW_CLASSIFIER_ALLOW_WITHOUT_PROXY = True`. |

A refused destination produces an explanatory error at save/test time and
no request.

## Request

```http
POST <classifier url>
Content-Type: application/json
User-Agent: ZulipMessageReview/<zulip version>
X-Zulip-Message-Review-Token: <per-configuration secret>
```

```json
{
  "test": false,
  "held_message_id": 17,
  "version": 2,
  "realm": {"id": 2, "host": "example.zulipchat.com"},
  "channel": {"id": 5, "name": "help"},
  "topic": "install help",
  "content": "How do I ...",
  "sender": {
    "id": 31,
    "role": "member",
    "is_bot": false,
    "account_age_days": 3
  },
  "attachments": [{"name": "log.txt", "size": 1204}]
}
```

- `content` is the raw Markdown.
- `sender.role`: `owner | administrator | moderator | member | guest`.
- No sender name or email, no attachment contents or URLs, no other
  messages, no reviewer information.
- Timeout: 10 seconds total.

## Response

HTTP 200 with JSON, at most 64 KiB:

```json
{"verdict": "review", "reason": "Possible advert"}
```

| Field | Type | Rules |
|---|---|---|
| `verdict` | string, required | `"approve"`, `"reject"` or `"review"`. |
| `reason` | string, optional | Truncated to 500 characters. Shown to reviewers only; for `reject` it is **not** shown to the sender. |

## How the server uses the answer

| Answer | Effect |
|---|---|
| `approve` | The message is delivered, recorded as resolved by the classifier — only if the item is still pending, still at the `version` sent, and not claimed by a reviewer, and the sender may still post. Otherwise the verdict is stored for reviewers (if the version matches) or discarded (if not). |
| `reject` | The message is rejected and recorded as resolved by the classifier, under the same three conditions. |
| `review` | The item stays in the queue with verdict and reason shown. |
| Non-200, non-JSON, missing/unknown `verdict`, body too large, redirect | Error. Item stays in the queue; reviewers see "Classifier failed" with a short cause. |
| Connection error or 5xx | One retry 30 seconds later; then as above. |
| No answer within 10 seconds | Error, no retry. |

A classifier failure never delivers and never rejects a message.

## Test response to the administrator

```json
{"result": "success", "ok": true, "status_code": 200, "duration_ms": 184, "body_preview": "{\"verdict\": \"review\"}"}
```

`ok` is true only for a valid 200 answer as defined above. `body_preview`
is at most the first 2,000 characters of the body, as a string, and is
displayed as plain text. Rate limit: 5 per minute and 30 per hour per user.
