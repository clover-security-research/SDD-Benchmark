# Contract: Notifications, Activity, typed events, audit log, settings

## Notifications (`files_sharing` Notifier)

| Subject | Recipient | Object | Rich subject / message | Actions |
|---|---|---|---|---|
| `access_request_new` | each decider | `access_request` / `{requestId}` | "{requester} requests {level} access to {file}" / requester message (plain) | `approve` (POST `…/access-requests/{id}/approve`, primary; only if within ceiling), `approve_view` (POST `…/{id}/approve-view`), `decline` (POST `…/{id}/decline`) |
| `access_request_approved` | local requester | `access_request` / `{id}` | "{decider} gave you {level} access to {file}" (link to `/f/{fileid}`) | — |
| `access_request_declined` | local requester | `access_request` / `{id}` | "Your request for access was declined" / note | — |
| `access_request_expired` | local requester | `access_request` / `{id}` | "Your request for access expired" | — |

`{requester}` is a `user` rich parameter for local requesters and a `highlight` parameter (plain text) otherwise. `{file}` is only rendered for recipients who can access the item; requester-facing subjects for non-approved outcomes do not name the item. Leaving `pending` calls `INotificationManager::markProcessed()` for object `access_request`/`{id}` (all deciders).

## Activity

Type `access_request` (setting `OCA\Files_Sharing\Activity\Settings\AccessRequests`, stream default on, mail default off). Provider `OCA\Files_Sharing\Activity\Providers\AccessRequests`. Object `files` / `{fileId}`; affected users: owner + current deciders.

| Subject | Parameters |
|---|---|
| `request_created` | requester, level, file |
| `request_approved` | requester, decider, level, file |
| `request_auto_approved` | requester, rule (`group`/`domain` value), rule creator, file — rendered "approved automatically (rule by {creator})" |
| `request_declined` | requester, decider, file |
| `request_withdrawn` | requester, file |
| `request_expired` | requester, file |
| `rule_added` / `rule_removed` | actor, kind, value, folder |

## Typed events (public, `OCA\Files_Sharing\Event`)

```text
AccessRequestEvent extends OCP\EventDispatcher\Event
  getAction(): 'created'|'approved'|'auto_approved'|'declined'|'withdrawn'|'expired'|'replaced'
  getRequestId(): int
  getFileId(): int
  getPath(): ?string            // owner-relative path, null if unknown
  getRequesterType(): string
  getRequesterId(): string
  getLevel(): string            // requested or decided
  getActor(): ?string           // decider / rule creator uid; null for requester or system
  getShareId(): ?int
  getRuleId(): ?int

AccessRuleEvent extends Event
  getAction(): 'added'|'removed'; getRuleId(); getFolderId(); getKind(); getValue(); getActor()
```

## Audit log (`apps/admin_audit/lib/Listener/AccessRequestEventListener.php`)

One line per event via the existing `Action` logger, e.g.:

```text
Access request "%(requestId)s" %(action)s: requester %(requesterType)s "%(requesterId)s", item "%(fileId)s" (%(path)s), level "%(level)s", decider "%(actor)s", share "%(shareId)s"
Access request rule "%(ruleId)s" %(action)s on folder "%(folderId)s": %(kind)s "%(value)s" by "%(actor)s"
```

## Background jobs (`info.xml`)

- `OCA\Files_Sharing\AccessRequest\BackgroundJob\ExpireAccessRequestsJob` — `TimedJob`, hourly (expiry, stale `processing` reset, purge after 90 days).
- `OCA\Files_Sharing\AccessRequest\BackgroundJob\ProcessAccessRequestJob` — `QueuedJob`, argument `{requestId}`; resolves item/deciders, applies rules, sends notifications and emails.

## Admin settings (Settings → Sharing → Access requests)

| Key (`files_sharing` app config) | Type | Default |
|---|---|---|
| `access_requests_enabled` | bool | `true` |
| `access_requests_allow_email` | `''\|yes\|no` | `''` → follows "Allow users to share via email" |
| `access_requests_allow_federated` | `''\|yes\|no` | `''` → follows "Allow users to send shares to other servers" |
| `access_requests_auto_approve` | bool | `true` |
| `access_requests_expiry_days` | int 1–90 | `30` |
| `access_requests_trusted_servers` | string[] (hostnames, IPs, CIDR) | `[]` |

Also settable with `occ config:app:set files_sharing <key> --value=…` (and `--type=array` for the list).
