# Contract: File Provisioning of Change Sources

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Sources API**: [sources-api.md](./sources-api.md)

FR-002 requires file provisioning. FR-045 limits it to server administrators. This contract is a proposal for planning; the spec left the detailed design to planning (spec Assumptions, Dependencies).

## Scope

- Provisioned sources are created or updated from files in the provisioning directory at startup and on the provisioning refresh cycle, following the existing provisioning pattern in `pkg/services/provisioning/`.
- A provisioned source is marked `provisioned` and cannot be edited, disabled or deleted in the UI. Its secrets are only settable from the file (or from an environment variable reference), never from the UI.
- Provisioning cannot read secrets back out. A provisioned source's signing secret is shown once, in the server log as an audit line that names the source but not the secret (decision: secrets are set by the operator, who already holds them, so no log echo is needed; the audit line records only that a secret was set).

## File format

```yaml
apiVersion: 1
changeSources:
  - orgId: 1
    name: payments-ci
    type: github
    defaultLabels:
      service: payments-api
      env: prod
    linkedDashboards:
      - payments-overview
    alsoPostOrgIds: [2, 3]
    quietDuringDeploys: true
    deployWindowMinutes: 15
    enrichmentEnabled: true
    signingSecret: $CHANGE_EVENTS_PAYMENTS_SECRET
    enrichmentToken: $CHANGE_EVENTS_PAYMENTS_GH_TOKEN
    state: active
```

| Field | Rules |
|---|---|
| `orgId` | Must exist. The provisioning file is a server-admin action, so the "Also post to" admin check (spec Assumptions) is bypassed for provisioned sources. The audit line records that the source was provisioned. |
| `name` | Same uniqueness rules as the API (name is unique per org across all states). |
| `type` | `github`, `gitlab`, `argocd`, `generic` |
| `signingSecret` | Required for `github`, `gitlab`, `generic`. Environment variable reference (`$NAME`) or literal. Stored encrypted. Not required for `argocd`. |
| `argocdCredential` | Not provided by file. Generated on first provisioning, the same way as the API. Retrieved from the UI by source readers. |
| `enrichmentToken` | Optional. Write-only, same as the API. |
| `state` | `active` or `disabled`. `deleted` is not accepted in files. |

## Removal

- Removing a source from the file does not delete it. It is marked as no longer provisioned and keeps working, so a file edit cannot break ingest. Deletion stays a UI or API action (FR-027).
- Renaming a provisioned source creates a new source. The old one must be deleted through the UI or API.

## Errors

- Invalid entries are logged with the entry index and the reason. The other entries are still applied.
- An unknown `orgId`, a duplicate name, or an invalid type is an error for that entry only.

## Terraform

The Terraform provider (FR-002) is out of this repository. It uses the Sources API in [sources-api.md](./sources-api.md). This contract does not add any Terraform-specific behavior.
