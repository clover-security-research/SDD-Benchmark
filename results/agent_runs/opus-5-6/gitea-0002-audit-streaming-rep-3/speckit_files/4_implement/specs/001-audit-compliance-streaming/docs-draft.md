# Draft for the Documentation Repository

Text for the companion pull request in https://gitea.com/gitea/docs. The two configuration blocks are copied verbatim from `custom/conf/app.example.ini`.

## Configuration cheat sheet

```ini
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;[audit]
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;; Where security relevant events are recorded: "disabled" or "database".
;; With "database" the events are shown in the admin, organization, repository
;; and user settings.
;RECORD_OUTPUT = disabled
;;
;; Days to keep recorded events, 0 keeps them forever. Pruning is done by the
;; "cron.delete_old_audit_events" task.
;; With COMPLIANCE, this is only the starting value when COMPLIANCE is first turned on, and only if it is set here.
;; Without a value, compliance starts with 365 days. Afterwards site admins change it in the admin settings.
;RETENTION_DAYS = 30
;;
;; Compliance mode: record all security relevant events with secrets removed, protect the log against changes,
;; allow sending it to external systems, and refuse actions which cannot be recorded. Implies RECORD_OUTPUT = database.
;; All nodes of an installation must use the same value, so stop all of them before changing it.
;COMPLIANCE = false
;;
;; The lowest number of days to keep events that can be set in the admin settings, at least 1. Only used with COMPLIANCE.
;MIN_RETENTION_DAYS = 90
;;
;; Key protecting the log against changes, at least 32 characters. It is generated and saved here when COMPLIANCE is
;; first turned on. Back it up, it cannot be replaced later, and Gitea does not start with a different one.
;; All nodes of an installation need the same key.
;INTEGRITY_KEY =
;;
;; Alternative location of the key, it cannot be combined with INTEGRITY_KEY. Example: file:/etc/gitea/audit_key
;INTEGRITY_KEY_URI =
```

```ini
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;; Delete audit events which are older than the retention period.
;; Only registered when [audit].RECORD_OUTPUT records events and RETENTION_DAYS is set, or with [audit].COMPLIANCE.
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;[cron.delete_old_audit_events]
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;ENABLED = true
;RUN_AT_START = false
;NOTICE_ON_SUCCESS = false
;SCHEDULE = @every 24h
;; Defaults to [audit].RETENTION_DAYS. Ignored with [audit].COMPLIANCE, which uses the age from the admin settings.
;OLDER_THAN = 720h
```

## Audit compliance mode

With `[audit] COMPLIANCE = true`, Gitea records every security relevant action, removes secrets before events are stored, protects the log against changes, and can send events to a SIEM. An action that cannot be recorded is refused with the status 503. Events are on **Site Administration → Audit** and, for owners, on **Audit Log** in the settings of an organization.

### Turning it on

1. Stop all nodes. Nodes with different settings must not run at the same time.
2. Set `COMPLIANCE = true` in the `[audit]` section on every node.
3. Start one node. It creates `INTEGRITY_KEY`, saves it to `app.ini`, and removes secrets from events that were recorded earlier.
4. Copy the key to the other nodes and start them.
5. Add a destination on **Site Administration → Audit → Streams**. Without one, somebody who controls the server can remove the log without a trace elsewhere.

If `app.ini` is read-only, create the key yourself, for example with `openssl rand -hex 32`, and set `INTEGRITY_KEY` or `INTEGRITY_KEY_URI`.

To turn the mode off, stop all nodes, change the setting on all of them, and start them again. This is recorded and sent to the destinations. Keep `INTEGRITY_KEY` in place, otherwise turning the mode on again reports possible tampering. Existing events stay and can be verified after the mode is turned on again.

### Backing up the key

Back up `INTEGRITY_KEY` together with `app.ini`, but apart from the database: who has both can forge the log. The key cannot be replaced. Without it, Gitea does not start in compliance mode, and the log cannot be verified.

### Destinations

| Type | Address | Delivery |
|---|---|---|
| HTTPS | `https://siem.example.com/events` | One JSON object per line, up to 500 events per request. Gitea repeats the request until it gets a 2xx status, so an event can arrive more than once. Use its `id` to remove duplicates. |
| Syslog over TLS | `syslog+tls://siem.example.com:6514` | RFC 5424 messages with a JSON body |

Syslog has no confirmation. Gitea notices a closed or refused connection, but not that a receiver dropped what it had already accepted. Prefer HTTPS if no event may be lost, or compare the `sequence` of received events, which has no gaps.

Destinations follow `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`. A receiver on a private network needs an entry with its IP address or network, such as `10.1.2.3` or `10.1.0.0/16`. The certificate of the receiver must be trusted by the operating system of the Gitea server. Redirects are not followed. Syslog does not use the configured proxy. If HTTPS destinations are reached through a proxy, the proxy resolves their names, so configure it to refuse internal addresses.

Owners of organizations can add destinations for the events of their organization. They only see a general reason if a delivery fails.

### Retention and legal holds

The age at which events are removed is set on **Site Administration → Audit → Retention**. `RETENTION_DAYS` in `app.ini` is only the starting value. Shortening it, and lifting a legal hold, take effect after 7 days, and all site admins are notified. `MIN_RETENTION_DAYS` limits how short it can be.

### Verifying the log

**Site Administration → Audit → Integrity** checks that no event was changed, removed or inserted. Gitea records a checkpoint every hour and sends it to the destinations. Enter the `sequence` and `mac` of an event that a receiver has kept, to also detect that the end of the log was cut off.

### Limits

- Somebody who controls the server or its configuration can defeat the protection on the server itself. Only events that were already sent elsewhere are safe from them.
- Events are linked to the log within about a second. An event that is deleted from the database before that is not noticed.
- Syslog cannot confirm receipt, see above.
- Failed sign-ins of existing accounts are recorded, so outsiders can make the log grow. Use the rate limits of a reverse proxy.
- Putting back an old copy of the whole database looks consistent. Verify with a checkpoint that a receiver has kept to notice it.

### Privacy

Events contain the names of accounts and the IP addresses they used, also after an account is deleted. They are kept until retention removes them and are sent to the destinations. Mention this in the privacy notice of your instance, and choose the retention age accordingly.
