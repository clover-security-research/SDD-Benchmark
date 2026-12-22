# Contract: Configuration, Webhook, Audit, Logging

## `app.ini`

New section, documented in `custom/conf/app.example.ini` and in a companion PR to the docs cheat sheet:

```ini
;[service_desk]
;; Enable Service Desk for this instance. Email intake also requires [email.incoming] ENABLED = true.
;ENABLED = false
;; How long a portal sign-in link stays valid.
;PORTAL_LINK_VALIDITY = 168h
;; Maximum number of remote images downloaded per incoming message.
;MAX_REMOTE_IMAGES = 20
;; Maximum size of one downloaded remote image, in bytes.
;MAX_REMOTE_IMAGE_SIZE = 5242880
```

Existing settings this feature uses, unchanged:

- `[email.incoming] *` for intake.
- `[mailer] FROM` for outbound mail.
- `[attachment] ALLOWED_TYPES` and `MAX_SIZE` for attachment limits.
- `[service] ENABLE_CAPTCHA` and `CAPTCHA_TYPE` for the web form.
- `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST` as the remote-image host policy, under the usage name `service-desk-images`.
- `[queue.service_desk_images]` for queue tuning.

## Webhook event `desk_request`

- **Settings**: a new checkbox "Service Desk requests" under the custom events in the webhook settings.
- **Event type**: `HookEventDeskRequest = "desk_request"`.
- **Header**: `X-Gitea-Event: desk_request`.

```text
DeskRequestPayload {
  action: "created" | "replied" | "escalated"
  request: DeskRequest            // see rest-api.md; includes reporter email (webhooks are configured by repo admins)
  comment?: Comment               // for "replied"; is_internal is always false (only public replies fire "replied")
  escalation?: DeskEscalation     // for "escalated"
  repository: Repository
  sender: User                    // desk bot for customer messages, the agent otherwise
}
```

- **Events**:
  - `replied` fires for public messages from customers and from agents.
  - `issues` and `issue_comment` keep firing for desk requests (FR-043).
  - `issue_comment` payloads carry `comment.is_internal`.
- **Providers**: every provider converter in `services/webhook/` gets a text rendering. For example: "New request #412 in halvard/support: OTA update fails", "Reply on request #412", "Request #412 escalated to halvard/firmware-ota#88".

## Audit events (`models/audit/action.go`)

| Action | Message |
|---|---|
| `repository:service_desk:enable` | Enabled Service Desk on repository {scope}. |
| `repository:service_desk:disable` | Disabled Service Desk on repository {scope}. |
| `repository:service_desk:agent_teams` | Changed Service Desk agent teams of repository {scope} to {teams}. |
| `repository:service_desk:escalation_target_add` | Added {target} as Service Desk escalation target of repository {scope}. |
| `repository:service_desk:escalation_target_remove` | Removed {target} as Service Desk escalation target of repository {scope}. |
| `repository:service_desk:web_form` | Changed Service Desk web form of repository {scope} to {enabled}. |

These are recorded with `audit.Record(ctx, action, repo, kv...)` from the shared service function, so the web UI and the API produce the same events.

## Logging (FR-045)

- **Every message, at debug level**: one line with the desk (repo full name), the request number, the attachment count, the image count, and the outcome (`created`, `commented`, `threaded`, `dropped:auto-reply`, `dropped:unknown-desk`, `dropped:disabled`, `dropped:duplicate`).
- **Errors**: logged at error level without the sender address.
- **Sender addresses**: appear only in debug lines.
