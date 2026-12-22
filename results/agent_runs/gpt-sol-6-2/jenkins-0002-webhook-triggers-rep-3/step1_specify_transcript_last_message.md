Created the [Inbound Webhook Triggers specification](specs/001-inbound-webhook-triggers/spec.md) in `specs/001-inbound-webhook-triggers`. All 16 items in the [requirements checklist](specs/001-inbound-webhook-triggers/checklists/requirements.md) passed, and no clarification markers remain.

The specification records three decisions that affect the PRD’s behavior. Redelivery requires build permission, delivery details mask credentials and sensitive fields, and callbacks require administrator-approved destinations. It also includes a Generic `curl` example and defers sample sending, a dedicated Bitbucket Data Center preset, and NDJSON export.

The feature directory is registered in `.specify/feature.json` and ready for `$speckit-plan`. Only the specification step was run.