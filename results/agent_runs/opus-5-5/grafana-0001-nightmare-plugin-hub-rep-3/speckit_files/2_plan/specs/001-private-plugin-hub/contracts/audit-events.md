# Audit Event Contract: Plugin Hub

The emitter lives in `apps/pluginhub/pkg/audit`. The OSS sink is the `pkg/apiserver/auditing` logger with category `pluginhub`. Enterprise can supply a different sink through Wire. See FR-080, SC-008, and research R-12.

## Record schema (JSON)

```json
{
  "category": "pluginhub",
  "action": "entry.approve",
  "actor": { "uid": "user:abc123", "type": "user|service-account|app" },
  "accountId": "acct-42",
  "pluginId": "acme-snowflake-datasource",
  "version": "2.3.1",
  "stack": "stacks-123",
  "outcome": "success|failure|denied",
  "reason": "SelfApprovalForbidden",
  "trigger": "manual|auto_provision|auto_update",
  "time": "2026-11-27T10:00:00Z"
}
```

`stack` is present only for stack-scoped actions. `reason` is present only when the action fails or is denied, and it is a machine reason code from [pluginhub-api.md](./pluginhub-api.md). It is never free text that might contain request data.

## Actions (must be complete; every action has a unit test)

`entry.submit`, `entry.approve`, `entry.reject`, `entry.revoke`, `install.create`, `install.update`, `install.uninstall`, `install.pin`, `install.unpin`, `install.disable` (revoked as security-critical), `template.create`, `template.update`, `template.approve`, `template.reject`, `signingkey.create`, `signingkey.rotate`, `signingkey.retire`, `signingkey.sign`, `settings.allowedsources.update`, `settings.internalids.update`, `settings.airgapped.update`, `stacksettings.autoprovision.update`.

## Rules

- Secret values, template `secure` contents, private keys, artifact bytes, and request bodies are **never** included (FR-080, SC-007).
- Denied requests (missing permission, self-approval, cross-account access) are also audited with `outcome: denied`.
- For a cross-account `404`, the event is recorded only for the caller's own account and does not name the other account's object.
