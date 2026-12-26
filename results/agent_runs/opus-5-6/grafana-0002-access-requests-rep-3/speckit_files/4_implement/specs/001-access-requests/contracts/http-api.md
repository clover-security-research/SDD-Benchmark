# Contract: HTTP API

**Spec**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

JSON over the existing `/api` router. Errors use `errutil` (`message`, `messageId`). Every endpoint except the Slack callback needs a signed-in session.

- `enabled = false` or the toggle off: request and policy endpoints return 404. Revoking, giving up, keeping side effects and listing grants stay available while grants exist.
- Requester endpoints accept only human users. Service accounts, API keys and anonymous users get 403 `accessrequests.human-required`.
- A request the caller may not see returns 404, never 403.

## Permissions

| Action | Default holders | Meaning |
|---|---|---|
| `accessrequests:read` | None, Viewer, Editor, Admin | Use the list and detail endpoints. Rows are always filtered per viewer |
| `accessrequests:decide` | None, Viewer, Editor, Admin | May decide *if also* a resolved approver or org admin |
| `accesspolicies:write` | None, Viewer, Editor, Admin | May edit a policy *if also* holding standing Admin on its home |

These allow an administrator to withdraw the ability. They never grant authority alone. All authority checks use standing access read from the database ([research R4](../research.md#r4-deciding-standing-access-only)).

## Requests: `/api/access-requests`

### `GET /preview?kind=&uid=&orgId=`

`kind` is `dashboard`, `folder`, `datasource`, `team` or `org`. `orgId` defaults to the current org. For an elevation from a dashboard, use `kind=dashboard&for=role_elevation`.

Member of the org:

```json
{
  "member": true,
  "target": { "kind": "dashboard", "uid": "pay-1", "title": "Payments latency" },
  "options": [
    { "kind": "resource", "levels": ["View", "Edit", "Admin"], "available": true },
    { "kind": "role_elevation", "levels": ["Editor", "Admin"], "available": false, "reason": "externally-managed-role" }
  ],
  "duration": { "defaultSeconds": 3600, "maxSeconds": 28800, "permanentAllowed": false },
  "approvers": ["Jonas Berg"],
  "notifiesSlack": true,
  "pendingRequestUid": null
}
```

Not a member: the same response whether or not the target exists.

```json
{ "member": false, "org": { "id": 2, "name": "EMEA" }, "duration": { "defaultSeconds": 3600, "maxSeconds": 28800, "permanentAllowed": false } }
```

404: unknown target (members), or unknown org or cross-org requests off (non-members). 429: over the limit.

### `POST /`

```json
{
  "orgId": 1,
  "kind": "resource",
  "target": { "kind": "dashboard", "uid": "pay-1" },
  "level": "View",
  "duration": "4h",
  "justification": "Investigating checkout errors",
  "home": { "kind": "folder", "uid": "payments" },
  "extends": null
}
```

- `kind` is `resource`, `team_membership` or `role_elevation`. Elevation uses `role` instead of `level`.
- `target` for an elevation is the dashboard it was requested from, or the org.
- `home` is optional and is only checked, never trusted.
- `duration` is a Go duration, or `"permanent"` for team membership.
- Unknown fields are rejected, including any attempt to name another requester.

**201** returns the requester view below. If on-call approval succeeded, `state` is already `approved`.

| Status | `messageId` (`accessrequests.` prefix) | When |
|---|---|---|
| 400 | `invalid-justification`, `invalid-duration`, `invalid-level` | Validation |
| 400 | `home-mismatch` | The stated home does not match the target |
| 403 | `kind-not-allowed`, `elevation-disabled` | Policy or org setting |
| 409 | `already-pending`, `already-has-access` | |
| 409 | `externally-managed` | Role or team is managed by an identity provider |
| 422 | `no-approver` | Nobody else could decide |
| 429 | `too-many-pending`, `rate-limited` | |

Non-members only ever receive 201, 400 for malformed input, 404 as in preview, 409 `already-pending`, or 429.

### `GET /{uid}`

Requester view:

```json
{
  "uid": "ar_9f", "orgId": 1, "view": "requester",
  "kind": "resource", "level": "View", "durationSeconds": 14400,
  "justification": "Investigating checkout errors",
  "state": "pending", "createdAt": 1798200000, "expiresAt": 1798804800,
  "target": { "kind": "dashboard", "uid": "pay-1", "title": "Payments latency" },
  "approvers": ["Jonas Berg"], "notifiedSlack": true,
  "grant": null,
  "timeline": [{ "type": "submitted", "at": 1798200000, "actor": "Ines Duarte" }],
  "actions": { "cancel": true, "giveUp": false, "extend": false }
}
```

A non-member requester does not get `target.title`, `approvers` or `notifiedSlack`.

Approver view: `"view": "approver"`, plus

```json
{
  "requester": { "name": "Ines Duarte", "login": "ines", "email": "ines@example.com" },
  "summary": {
    "folderPath": ["Platform", "Payments"], "description": "", "tags": ["slo"],
    "dashboards": { "count": 0, "titles": [] },
    "datasource": null,
    "admins": ["Jonas Berg"]
  },
  "approvals": { "required": 2, "eligible": 1 },
  "overPolicyLimit": false,
  "notified": { "email": 3, "contactPoint": "payments-slack" },
  "sideEffects": [{ "uid": "se_1", "kind": "service_account", "name": "deploy-bot", "state": "open" }],
  "actions": { "approve": true, "deny": true, "revoke": false, "keepSideEffects": false }
}
```

`summary.datasource` holds `type`, `url` (user info and query string removed), `database` and `user`. `grant`, when present, holds `state`, `startsAt`, `endsAt`, `overdue` and `applyFailed`. `sideEffects` is shown to org admins and the grant holder.

The requester always gets the requester view, even when they are also an approver or org admin.

### `GET /?role=requester|approver&state=&page=&perPage=`

`role=requester` lists the caller's requests in all orgs. `role=approver` lists requests in the current org that they may decide, or have decided, or all of them for org admins. Returns `{ "items": [], "totalCount": 0, "pendingCount": 0 }`; `perPage` is at most 100. Org admins may add `overdue=true`.

### Actions

| Endpoint | Body | Who |
|---|---|---|
| `POST /{uid}/decision` | `{ "outcome": "approve"\|"deny", "channel": "web"\|"email", "reason": "" }` | Approver or org admin, never the requester |
| `POST /{uid}/cancel` | none | Requester, while pending |
| `POST /{uid}/revoke` | `{ "reason": "" }` | Approver or org admin; the requester to give up their own |
| `POST /{uid}/side-effects/{sideEffectUid}/keep` | none | Standing org admin, not the grant holder |

`decision` returns the approver view. `channel` only records whether the page was opened from an email and has no effect on authority.

| Status | `messageId` | When |
|---|---|---|
| 403 | `own-request`, `not-an-approver` | |
| 409 | `already-decided` | Body includes the existing outcome |
| 409 | `over-policy-limit` | The rules changed, or a non-member asked for too long. Only deny is possible |

### `POST /integrations/slack/actions`

No session. `application/x-www-form-urlencoded` with `payload`, signed by Slack.

- **401** with an empty body: missing, wrong or old signature, unknown request, or a contact point no longer eligible. All look the same.
- **200** with an empty body: accepted. The result appears by updating the message or as an ephemeral reply.

Button values contain only the request UID and `approve` or `deny`. See [research R8](../research.md#r8-slack) for the order of checks.

## Policies: `/api/access-policies/{homeKind}/{homeUID}`

`homeKind` is `folder`, `team`, `datasource` or `org`. For `org`, `homeUID` is `default`. All require standing Admin on the home or standing org admin; `org` requires the latter.

### `GET /`

```json
{
  "source": "own",
  "inheritedFrom": null,
  "version": 3,
  "approvers": [{ "kind": "team", "uid": "sre", "name": "SRE" }],
  "requiredApprovals": 1,
  "maxDuration": "8h", "defaultDuration": "1h",
  "allowedKinds": ["resource", "role_elevation"],
  "contactPointUID": "payments-slack",
  "slack": { "buttons": "needs-confirmation", "reason": "connection-changed" },
  "onCallSource": { "type": "custom", "url": "https://oncall.example.com/now", "headers": [{ "name": "X-Key", "isSet": true }], "emailsPath": "$.users[*].email" },
  "allowPermanentMembership": false,
  "elevationDelegation": null,
  "canEditDelegation": false
}
```

`source` is `own`, `inherited`, `org` or `builtin`. `slack.buttons` is `on`, `needs-confirmation`, `needs-signing-secret` or `unavailable`. Secrets are only ever reported as `isSet`.

### `PUT /`

Same fields plus `version` (409 `version-conflict` if stale) and write-only `secureFields`. Leaving a secret out keeps it; changing the source's type or address requires all of them again (400 `secrets-required`).

If `elevationDelegation` differs from the stored value and the caller is not a standing org admin: 403 `delegation-requires-org-admin`. A contact point the caller cannot read: 400 `invalid-contact-point`, the same as one that does not exist. A custom host that is not allowed: 400 `host-not-allowed`.

### Other policy endpoints

| Endpoint | Result |
|---|---|
| `DELETE /` | Removes the policy so the inherited one applies. Org admin only if it has a delegation |
| `POST /confirm-slack` | Confirms the current connection. Body `{ "fingerprint": "..." }` must match what `GET` showed as `slack.fingerprint` |
| `POST /test-oncall` | Body: an on-call source as in `PUT`. Returns `{ "status": 200, "body": "...", "emails": [], "error": null }`. Same limits as a real lookup; body cut at 64 KB; stored secrets that appear in it are masked. Limited to 10 per minute per user. For a delegation's source, org admins only |

Stored secrets are used by `test-oncall` only when type and address match the saved source.

## Settings

| Endpoint | Who |
|---|---|
| `GET`, `PUT /api/access-requests/settings` | Standing org admin. `{ "enabled": true, "elevationEnabled": true, "crossOrgEnabled": true }` |
| `PUT`, `DELETE /api/access-requests/slack-connections/{contactPointUID}` | Standing right to update that contact point. `{ "signingSecret": "..." }`, never returned |

## Additions made during implementation

These fill gaps found while building. Nothing above changes.

- **Every view** also has `orgName`, `closedAt` and `extendsRequestUid` (null unless it is an extension). `actions` always has all of `cancel`, `giveUp`, `extend`, `approve`, `deny`, `revoke`, `keepSideEffects`.
- **`grant`** is `{ "uid", "state", "startsAt", "endsAt", "permanent", "overdue", "applyFailed" }`. `POST /` takes this `uid` as `extends`.
- **Timeline entries** are `{ "type", "at", "actor", "channel", "reason", "onCall", "endReason", "endsAt" }`; empty fields are left out.
- **List items** are the same views, with an empty `timeline`.
- **`GET /api/access-policies/{homeKind}/{homeUID}/contact-points`** returns `[{ "uid", "name" }]`: contact points with a Slack integration that the caller may read. Same access as the policy.
- **`GET /api/access-requests/slack-connections/{contactPointUID}`** returns `{ "isSet": true }`, for whoever may set it.
- **Policy `PUT`**: on-call sources are written as `{ "type", "url", "region", "scheduleId", "emailsPath", "headerNames": [] }`. `secureFields` is `{ "onCall": { "apiKey": "...", "header.X-Key": "..." }, "elevationOnCall": { ... } }`. `elevationDelegation` is `{ "approvers": [], "onCallSource": null }`. In `GET`, a source has `apiKeySet` and `headers` instead of secrets. `PUT` returns the same body as `GET`.
- **`POST /test-oncall`** body: `{ "source": {...}, "secureFields": { "apiKey": "..." }, "delegation": false }`.
- **Preview `reason`** is `kind-not-allowed`, `elevation-disabled`, `externally-managed-role`, `externally-managed-team`, `already-has-access`, `no-approver` or `unavailable`.
- **Preview** takes the other org as `org`, not `orgId`. Grafana already gives `orgId` a meaning on every URL: authentication looks the user up in that org, and `OrgRedirect` switches to it or answers 404. Links to pages keep `orgId`.
- **Basic role None** cannot be given permissions in Grafana (`accesscontrol.noneRoleAssignment`), so the three permissions are granted from Viewer up and not required from people whose role is None. The other checks apply to them unchanged.
- **List** also accepts `active=true` for org admins: all grants that have not ended.
- Durations in policies are Go durations, such as `"1h30m"` or `"8h0m0s"`.
