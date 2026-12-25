# Contract: Configuration

## `app.ini`

```ini
[service_desk]
;; Allow repositories to enable a service desk. Email intake also needs [email.incoming] ENABLED.
;ENABLED = false
;; How long a portal sign-in link can be used.
;PORTAL_LINK_VALIDITY = 168h
;; How long a portal session lasts.
;PORTAL_SESSION_LIFETIME = 168h
;; Remote images downloaded per message.
;REMOTE_IMAGE_MAX_COUNT = 20
;; Size is in MiB, like [attachment] MAX_SIZE.
;REMOTE_IMAGE_MAX_SIZE = 5
;; Addresses from To and Cc added as participants per message.
;MAX_CC_PER_MESSAGE = 10
;; New requests accepted per hour from one sender address, and per desk.
;MAX_REQUESTS_PER_SENDER = 10
;MAX_REQUESTS_PER_DESK = 300
```

With `ENABLED = false` the Service Desk unit is globally disabled: no tab, no settings, no form, portal or desk API, and desk mail is dropped. Existing requests keep their restrictions.

Remote image downloads follow `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`, and additionally never reach non-public addresses.

## Per desk (repository settings → Service Desk)

| Setting | Default |
|---|---|
| Enabled | off |
| Acknowledgement text | built-in |
| Web form | off |
| Download remote images | on |
| Support addresses | none |
| Escalation targets | none |
| Agent teams (organization repositories) | none |

## Audit actions

| Action | Recorded when | Metadata |
|---|---|---|
| `repository:desk:enable`, `repository:desk:disable` | Desk switched on or off | — |
| `repository:desk:form:update` | Web form toggled | `enabled` |
| `repository:desk:team:add`, `repository:desk:team:remove` | Agent team attached or detached in desk settings, or a team's Service Desk right changed for a desk repository | `team` |
| `repository:desk:target:add`, `repository:desk:target:remove` | Escalation target added or removed | `target` |

Issue create and delete events for requests omit the title.

## Cron

`cleanup_desk_portal_links`: daily, deletes expired sign-in links.
