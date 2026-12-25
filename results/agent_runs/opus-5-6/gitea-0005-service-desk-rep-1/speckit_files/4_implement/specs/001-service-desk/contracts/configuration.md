# Contract: Configuration

## `app.ini`

New section, read by `modules/setting/service_desk.go` and documented in `custom/conf/app.example.ini`.

```ini
[service_desk]
;; Enable Service Desk for this instance
ENABLED = false
;; How long an unused portal sign-in link stays valid
PORTAL_LINK_VALIDITY = 168h
;; Maximum number of remote images downloaded per message
MAX_REMOTE_IMAGES = 20
;; Maximum size of one remote image, in bytes
MAX_REMOTE_IMAGE_SIZE = 5242880
;; Name your mail server writes in its Authentication-Results header.
;; Set this only if the server always adds this header at the top and removes forged ones.
;; Leave empty to treat every emailed sender as unverified.
TRUSTED_AUTHSERV_ID =
```

| Case | Behavior |
|------|----------|
| `ENABLED = false` | Desk pages, settings, API and addresses behave as if they did not exist. Mail to `desk-…` addresses is left unprocessed and logged at debug level. |
| Negative or unparsable value | Startup fails with a message naming the setting |
| `MAX_REMOTE_IMAGES = 0` | No downloads |
| `[email.incoming]` disabled | The form and portal work; desk settings say that email intake is not configured |
| `[mailer]` disabled | Desk settings say that no email can be sent |

Existing settings that also apply: `[email.incoming]`, `[mailer]`, `[attachment]`, `[security] EGRESS_MODE` and allow/block lists, `[proxy]`, and the captcha settings in `[service]`.

## Desk settings

Page `/{owner}/{repo}/settings/service_desk`, for desk admins.

| Setting | Default | Who |
|---------|---------|-----|
| Enabled | off | Desk admin |
| Desk address (read-only, with copy button) | generated | Desk admin |
| Agent teams (organizations only) | none | Desk admin; owner to grant the unit ([R8](../research.md#r8-choosing-an-agent-team-fr-005)) |
| Acknowledgement text | empty | Desk admin |
| Support addresses | empty | Desk admin |
| Web form | off | Desk admin |
| Remote image downloads | on | Desk admin |
| Escalation: off, all repositories, or selected | off | Organization owner, owning user or site admin |

Enabling a desk on a public repository shows that requests are visible only to agents, and that everyone with write access to issues is an agent.

## Audit events

| Event | Details |
|-------|---------|
| Desk enabled, desk disabled | repository |
| Agent team added, agent team removed | repository, team |
| Web form enabled, web form disabled | repository |
| Escalation approval changed | old and new mode, repositories added and removed |
| Request escalated | request number, agent, target repository and issue |

No event contains a customer's name, address or text.
