# Contract: Webhooks

## Opt-in

A hook receives anything about a request only when its `desk_data` option is on. The option is off for every existing hook and for new hooks, and is independent of "send everything". It is set where the hook is edited (web and API), so only people who can manage the hook can turn it on.

## Event `desk_request`

Header `X-Gitea-Event: desk_request`.

```text
{
  "action": "created" | "replied" | "escalated",
  "request":   DeskRequest,               // see api.md; issue.is_desk_request is true
  "message":   DeskMessage | null,        // for "replied"; message.internal marks internal notes
  "escalation": DeskEscalation | null,    // for "escalated"
  "repository": Repository,
  "sender": User                          // the desk bot for customer messages
}
```

| Action | When |
|---|---|
| `created` | Request created by email or form |
| `replied` | Public message from a customer or agent, or an internal note (`message.internal: true`), including mirrored engineering comments |
| `escalated` | Request escalated |

## Existing events for requests

`issues`, `issue_assign`, `issue_label`, `issue_milestone` and `issue_comment` are delivered for requests to opted-in hooks only. `issue.is_desk_request` is `true`. Internal notes are delivered as `issue_comment` with `comment.internal: true`; public messages have `comment.internal: false`.

Chat-style hooks (Slack, Discord, Teams, Matrix, Telegram, Feishu, DingTalk, WeChat Work) render `desk_request` as a one-line summary with the request link and prefix internal notes with "Internal note".

Actions workflows are not triggered by requests.
