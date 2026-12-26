# Contract: Webhooks, settings and audit

## Webhooks

| Event | Payload | Sent for |
|---|---|---|
| `service_desk_request` | `IssuePayload` | Created, closed, reopened, title, labels, assignees, milestone, deleted |
| `service_desk_comment` | `IssueCommentPayload` | Public messages created, edited, deleted |

- Sent only if selected on that webhook. "All events" does not include them, also for existing webhooks.
- No event for internal or held messages. `comments` holds the number of public messages.
- User objects use placeholder addresses. Reporter name and address, reply address and participants are not included.
- Repository, owner and system webhooks follow the same rule. Chat formats reuse the issue and comment formatting.

## `app.ini`

```ini
[service_desk]
;ENABLED = false
;MAX_PARTICIPANTS = 20
;SIGN_IN_LINK_LIFETIME = 168h
;PORTAL_SESSION_LIFETIME = 24h
;MAX_REQUESTS_PER_DESK_HOUR = 300
;MAX_IMAGES_PER_MESSAGE = 20
;MAX_IMAGE_SIZE = 5      ; MB
;IMAGE_TIMEOUT = 10s
;IMAGE_ALLOWED_HOST_LIST =

[email.incoming]
;TRUSTED_AUTHSERV_ID =
```

The other limits in [R18](../research.md) are constants. New queue: `service_desk`. New cron task: `cleanup_service_desk`.

## Audit actions

| Action | When |
|---|---|
| `repository:service_desk:enable`, `:disable` | Desk status |
| `repository:service_desk:team:add`, `:remove` | Agent teams of a desk, from its settings page |
| `repository:service_desk:form` | Web form switched |
| `user:service_desk:escalation`, `organization:service_desk:escalation` | Escalation permission |

Changing a team's units already records `organization:team:permission`; check that it covers a change of the Service Desk unit alone.
