# Contract: Classifier Protocol

## Request

`POST` to the configured URL with `Content-Type: application/json`, when a message is held and after every edit:

```json
{"held_message_id": 71, "version": 2, "test": false,
 "message": "...", "topic": "install issues",
 "channel": {"id": 9, "name": "help"},
 "sender": {"id": 31, "role": 400, "account_age_days": 1, "is_bot": false},
 "attachments": [{"name": "log.txt", "size": 812}]}
```

Never included: attachment contents, email addresses, names of people, action links. For channel email messages, `sender` describes the gateway bot and `account_age_days` is that of the address creator, or 0.

## Response

HTTP 200 within 10 seconds, at most 64 KB:

```json
{"verdict": "approve", "reason": "optional text"}
```

`verdict` is `approve`, `reject` or `review`. `reason` is cut to 500 characters. Other fields are ignored.

| Outcome | Result |
|---------|--------|
| `approve`, `reject` | Applied if the item is pending, unclaimed and at the same version. If claimed, shown as advice. If the version differs, discarded |
| `approve`, but the sender can no longer post | Stays pending; the error is shown |
| `review` | Waits for a person; reason shown |
| Connection failure or 5xx | One retry after 30 seconds, then as below |
| Timeout, redirect, other status, invalid or oversized answer | Waits for a person; error category shown |
| Address blocked | As above, with "address not allowed" |

Nothing is ever approved because of a failure. Reviewers can act on the item at any time. Zulip does not authenticate itself to the classifier; operators can put a secret in the URL, which is why URLs are visible only to people who may edit them.

## Test

`POST /streams/{id}/review/classifier_test` sends a fixed artificial message with `"test": true` and `held_message_id` 0. It returns one of:

```json
{"result": "response", "status_code": 200, "duration_ms": 84, "body": "first 2,000 characters", "valid": true}
{"result": "blocked"}
{"result": "timeout"}
{"result": "connection_failed"}
```

`blocked` links to the operator documentation. The last three contain no further detail, including timing. Clients display `body` and all classifier reasons as plain text. URLs, bodies and message content are not logged.
