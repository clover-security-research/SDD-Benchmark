Created the [feature specification](./specs/001-actions-external-secrets/spec.md) in `specs/001-actions-external-secrets/`. All 16 items in the [quality checklist](./specs/001-actions-external-secrets/checklists/requirements.md) passed. No clarification markers remain.

The spec records Vault and AWS Secrets Manager as the 1.29 launch providers. It limits cache reuse to one job attempt with verified freshness, requires backend-enforced repository and environment identity, and makes passthrough an explicit owner grant. Version pinning is deferred to 1.30.

The specification is ready for `$speckit-plan`.