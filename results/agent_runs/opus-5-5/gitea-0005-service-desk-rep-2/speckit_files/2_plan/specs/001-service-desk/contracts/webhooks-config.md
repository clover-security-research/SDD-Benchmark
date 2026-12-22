# Contract: Webhooks, configuration, audit and metrics

## Webhook event `service_desk_request` (FR-038)

New `HookEventType` `service_desk_request`, selectable in the webhook "custom events" list. Delivered for desk requests of the hook's repository.

```text
ServiceDeskRequestPayload {
  action: "created" | "replied" | "escalated"
  request: ServiceDeskRequest        // see api.md
  comment?: Comment                  // for "replied" (public replies and customer messages)
  escalation?: ServiceDeskEscalation // for "escalated"
  repository: Repository
  sender: User                       // agent, or desk bot for customer messages
}
```

Existing `issues` and `issue_comment` payloads gain `issue.is_desk_request` and `comment.is_internal`.

## Configuration `[service_desk]` (`custom/conf/app.example.ini`)

| Key | Default | Meaning |
|---|---|---|
| `ENABLED` | `false` | Instance switch (FR-001) |
| `IMAGE_MAX_COUNT` | `20` | Remote images fetched per message |
| `IMAGE_MAX_SIZE` | `5MB` | Per remote image |
| `IMAGE_TIMEOUT` | `10s` | Per remote image request |
| `PORTAL_LINK_LIFETIME` | `168h` | Sign-in link validity |
| `ACK_PER_ADDRESS_PER_HOUR` | `5` | Acknowledgements per address |
| `PORTAL_LINKS_PER_ADDRESS_PER_HOUR` | `5` | |
| `PORTAL_LINKS_PER_IP_PER_HOUR` | `20` | |
| `FORM_SUBMISSIONS_PER_IP_PER_HOUR` | `10` | |

Remote image downloads follow `[security] EGRESS_MODE` / `ALLOWED_HOST_LIST` through `egress.NewSecurityPolicy` and the instance proxy settings. Email intake requires `[email.incoming] ENABLED`.

## Repository unit

`repo.service_desk` (type 11) in repository unit APIs and team unit maps (`units_map`), max permission `write`.

## Audit actions (FR-006)

`repo:service_desk:enable`, `repo:service_desk:disable`, `repo:service_desk:agent_team_add`, `repo:service_desk:agent_team_remove`, `repo:service_desk:web_form`, `repo:service_desk:remote_images`, `repo:service_desk:escalation_target_add`, `repo:service_desk:escalation_target_remove`. Scope: desk repository; actor: the admin.

## Metrics (FR-039, when `[metrics] ENABLED`)

| Metric | Labels |
|---|---|
| `gitea_service_desk_requests` | `desk`, `source` |
| `gitea_service_desk_first_response_seconds_median` | `desk` |
| `gitea_service_desk_escalated` | `desk` |
| `gitea_service_desk_customer_reopened` | `desk` |
