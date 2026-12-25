# Contract: Audit Events

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R-11

Every sharing action is recorded in the controller log and sent to every installed `ShareLinkAuditListener` (FR-041). Core has no audit API, so the extension point is the integration surface.

## Extension point

```text
jenkins.share.audit.ShareLinkAuditListener   (ExtensionPoint)
    void onEvent(ShareLinkAuditEvent event)
```

Called synchronously after the action is committed. Implementations must not throw; exceptions are logged and do not affect the action.

## Event

| Field | Type | Notes |
|-------|------|-------|
| `type` | enum | See the list below. |
| `at` | instant | When the action happened. |
| `linkId` | string | The full 43-character identifier (logged in full, as the spec requires; deployers treat logs as containing link access keys). |
| `jobFullName`, `buildNumber` | string, int | The shared build. |
| `actor` | string | User id of the user who acted, or `holder` for a holder action (download, page view is not an event). |
| `sharer` | string | User id of the link's sharer. |
| `sections` | list | Included sections. |
| `detail` | string, optional | For deliveries: channel and status. For limit events: the count and limit. Never a webhook URL in full. |

## Event types

| Type | When | FR |
|------|------|----|
| `CREATED` | A link is created (dialog, HTTP or CLI) | FR-041 |
| `EXTENDED` | A live link's expiry is extended | FR-005, FR-041 |
| `SHARED_AGAIN` | A new link is created from an existing one | FR-005, FR-041 |
| `REVOKED` | A link is revoked (single or bulk) | FR-030, FR-041 |
| `DELIVERY_SENT` | A delivery succeeded | FR-022, FR-041 |
| `DELIVERY_FAILED` | A delivery attempt failed (before a retry) | FR-026, FR-041 |
| `DELIVERY_GAVE_UP` | The third retry failed | FR-026, FR-041 |
| `EXPIRED` | A link's expiry passed (recorded the first time a request sees it, or on its clamp) | FR-041 |
| `DOWNLOAD_LIMIT_REACHED` | A new download was refused because the limit is used up | FR-017, FR-041 |
| `RERUN_STARTED` | A Run again queued a new build | FR-020, FR-041 |
| `SHARING_DISABLED` | The controller, a job or a folder turned sharing off, for the links it stops | FR-041 |

The spec's list in FR-041 is "create, extend, share again, revoke, delivery, expiry, download-limit use". `RERUN_STARTED` and `SHARING_DISABLED` are included because they change what holders can reach; both can be removed without affecting the rest of the contract.

## Log format

Logger `jenkins.share.audit`, level INFO, one line per event:

```text
share-link event=<TYPE> id=<linkId> job=<jobFullName> build=<number> actor=<actor> sharer=<sharer> sections=<list> [detail]
```

Log lines never contain a webhook URL, and email addresses are not logged (spec Assumptions).
