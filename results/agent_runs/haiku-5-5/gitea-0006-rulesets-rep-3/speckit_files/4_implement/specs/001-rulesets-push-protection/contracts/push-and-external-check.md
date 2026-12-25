# Contract: Push rejection and external check protocol

**Feature**: [spec.md](../spec.md) | **Research**: [research.md](../research.md) (R1, R8, R9)

Two external-facing contracts: what a contributor sees when a push is rejected, and what a policy service
receives and returns.

## 1. Push rejection message

Returned by the pre-receive hook for a ref update that fails at least one Active ruleset. Shown to the
user through the git client.

```text
Rejected by ruleset "protect-default" (rule: push protection)
  secret: AWS secret access key
  file: config/deploy.env, line 12, commit 3f9c1a2
  Review the blocked push: https://<gitea>/<owner>/<repo>/rules/blocked/<evaluation_id>
  Request a bypass: the same page, or push option `ruleset-bypass=<reason>`
```

Rules:

- Names the ruleset and the first failing rule. When several rules fail, each is listed on its own line.
- File and line are given for push protection only. Other rules name the offending commit.
- The link is absolute, built from the instance's configured public URL.
- A bypass hint appears only when the ruleset has reviewer team configured (FR-019).
- The message never contains the full secret value. It shows the masked form.

Evaluate-mode violations do not reject. They are recorded and the push proceeds. No rejection text is written.

## 2. Push option for bypass requests

- `ruleset-bypass=<reason>`: on a rejected push, files a bypass request for the blocking ruleset and ref with the given reason (FR-019). Valid only for the pusher whose push was rejected in the same operation.

The option is read in pre-receive from `GitPushOptions`. It does not change the outcome of the push. The
request is filed and the push is still rejected.

## 3. External check request (Gitea to policy service)

Sent by Gitea on push to a targeted ref and on pull request head update, for each external check the applicable
rulesets require. Sent after the push or update, not in pre-receive.

```http
POST <check URL>
Content-Type: application/json
User-Agent: Gitea
X-Gitea-Event: ruleset_check
X-Gitea-Delivery: <uuid>
X-Gitea-Signature: <hex HMAC-SHA256 of body with the check's shared secret>

{
  "repository": "owner/repo",
  "ref": "refs/heads/main",
  "old_commit": "<sha>",
  "new_commit": "<sha>",
  "pull_request": {"index": 12, "head_commit": "<sha>"} | null,
  "pusher": "username"
}
```

Signing follows the webhook scheme (FR-027). The shared secret is never sent in the request.

The `User-Agent` is the fixed string `Gitea`. It carries no instance or user identity.

## 4. External check response (policy service to Gitea)

| Response | Recorded status | Details |
| --- | --- | --- |
| 2xx, body readable | `success` if the body is exactly `success` (after trimming), otherwise `failure` | first 1 KB of body |
| non-2xx | `failure` | first 1 KB of body |
| body unreadable | `failure` | "response body could not be read" |
| timeout, connection error, after 3 retries | `failure` | error summary |
| redirect count above 5 | `failure` | "too many redirects" |

Rules:

- The check never reads as passing unless the final response is 2xx with body `success` (edge case: unreachable or slow).
- Retries apply to connection errors and 5xx responses, with increasing delays (FR-030).
- Redirects are followed up to 5 times (FR-028).
- The result is written as commit status `ruleset/<name>` on the head commit, with the details above in the status description (pull request checks panel and Insights).
