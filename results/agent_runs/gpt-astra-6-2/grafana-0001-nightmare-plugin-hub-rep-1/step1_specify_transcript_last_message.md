Created the [Plugin Hub specification](./specs/001-plugin-hub/spec.md) in `specs/001-plugin-hub/`. All 16 items in the [requirements checklist](./specs/001-plugin-hub/checklists/requirements.md) passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The specification resolves the PRD’s conflicting signing rules in favor of **signed-only loading**. Internal plugin IDs are account-wide, and legacy plugins must be signed before deployment.

It also records four operating assumptions: catalog previews show whether credentials are configured while keeping their values write-only, administrators choose the key-rotation cadence, automatic updates stay within the installed major version, and fleet installs default to five concurrent targets per account.