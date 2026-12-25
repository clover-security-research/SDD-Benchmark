# Contract: Web Interface

New pages exist only in compliance mode. Without it, navigation and pages are as today.

## Site: Admin → Audit

| Page | Path under `/-/admin` | Content |
|---|---|---|
| Events | `/audit/events` | Filters from the [API contract](./rest-api.md), listing, event details, export |
| Streaming | `/audit/streaming` | Site destinations: add, edit, test, pause, resume, remove. Organization destinations: view, pause, resume |
| Retention | `/audit/retention` | Retention, operator minimum, pending change with cancel, holds |
| Integrity | `/audit/integrity` | Verify, optionally with a checkpoint; recent results; acknowledge a discontinuity |
| Redaction | `/audit/redaction` | Core names (read-only) and site additions |

`/-/admin/monitor/audit_logs` and its `/export` keep working. In compliance mode they redirect to the new pages with their filters.

The user edit page gains a "Service account" checkbox, explained as a label only.

## Organization: Settings → Audit

| Page | Path under `/org/{org}/settings` | Content |
|---|---|---|
| Events | `/audit/events` | As above, for this organization and its repositories. Shows the retention age and any hold on the whole organization, without its reason |
| Streaming | `/audit/streaming` | This organization's destinations |

`/org/{org}/settings/audit_logs` redirects in compliance mode. The repository and user audit pages stay as they are and gain redaction.

## Behavior

- Access is resolved on every request, including form submissions. The interface is never the only check: a request outside the caller's permission returns 403 or 404.
- An invalid filter shows an error at the field and no results.
- A credential field shows only whether a value is stored. Changing the address empties it and makes it required if one was stored.
- Shortening retention, lifting a hold and acknowledging a discontinuity need a reason. The confirmation shows the date the change takes effect.
- Verification runs in the background, one at a time. The page shows that it is running.
- A refused privileged action shows "The change was not saved because it could not be recorded in the audit log."

### Destination errors

| Reader | Sees |
|---|---|
| Site admin | Category (blocked by network policy, name not resolved, connection failed, TLS failed, rejected with status, timeout), and time |
| Organization owner | "The destination is not allowed or could not be reached", and time |

## Notifications

By email through `services/mailer`, in the recipient's language, regardless of notification preferences. Site-level notices are also added to Admin → Notices, so they are visible without a mail server. Organization health also appears on its streaming page.

| Occasion | Recipients |
|---|---|
| Site destination paused, removed or redirected; hold lifted; retention shortened | All other active site admins |
| Site destination unhealthy or recovered | All active site admins |
| Organization destination unhealthy or recovered, or paused by a site admin | Owners of the organization |

"Other" excludes the person who acted. During impersonation that is the impersonating admin, so an impersonated site admin is notified.

Messages contain the actor, change, reason, effective date and a link. They never contain an address path or credential.
