# Contract: Configuration

Added to `custom/conf/app.example.ini` and the configuration page of the separate documentation repository.

```ini
[service_desk]
;; Allow repository admins to enable Service Desk.
;ENABLED = false
;; Validity of portal sign-in links and sessions. Sessions last at most 24h.
;PORTAL_LINK_LIFETIME = 168h
;PORTAL_SESSION_LIFETIME = 24h
;; Limits per hour.
;MAX_REQUESTS_PER_SENDER = 20
;MAX_REQUESTS_PER_DESK = 100
;MAX_MESSAGES_PER_SENDER = 60
;MAX_CONFIRMATIONS_PER_RECIPIENT = 5
;MAX_PORTAL_LINKS_PER_ADDRESS = 5
;MAX_PORTAL_LINKS_PER_CLIENT = 20
;MAX_FORM_SUBMISSIONS_PER_CLIENT = 10
;; Images linked in messages. IMAGE_MAX_SIZE is in bytes.
;IMAGE_MAX_COUNT = 20
;IMAGE_MAX_SIZE = 5242880

[email.incoming]
;; Comma separated names (authserv-id) of mail servers whose Authentication-Results header is trusted
;; to verify senders. The server must remove such headers from incoming mail before adding its own.
;; If empty, all email senders are shown as unverified.
;TRUSTED_AUTHSERV_IDS =
```

- Limits must be at least 1. Invalid values stop startup with an error, as for other settings.
- `ENABLED = true` with incoming mail off is valid: only the web form creates requests.
- `REPLY_TO_ADDRESS` with more than 25 characters before and after `%{token}` in the local part is reported as a startup problem, because reply addresses would exceed 64 characters.
- Image downloads follow the existing `[security] ALLOWED_HOST_LIST`, `EGRESS_MODE` and `[proxy]` settings. With a proxy, the proxy must restrict destinations.
- The scheduled task `cleanup_service_desk` runs daily and removes expired tokens, sessions and limit counters.

## Audit events

| Action | Recorded besides actor and repository |
|---|---|
| `repository:service_desk:enable`, `:disable` | |
| `repository:collaborator:team:add`, `:remove` (existing actions) | team |
| `repository:service_desk:form_enable`, `:form_disable` | |
| `repository:service_desk:escalation_scope` | mode, repositories |
| `repository:service_desk:escalate` | request number, target repository and issue number |
| `repository:service_desk:participant_remove` | request number, participant ID |
| `repository:service_desk:request_delete` | request number |

No titles, names or email addresses of customers are recorded.
