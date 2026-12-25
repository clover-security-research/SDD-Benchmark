Created the [Plugin Hub specification](./specs/001-plugin-hub/spec.md) in `specs/001-plugin-hub/`. All 16 [quality checklist](./specs/001-plugin-hub/checklists/requirements.md) items passed. The specification contains no unresolved clarification markers and is ready for `$speckit-plan`.

The specification resolves the PRD’s conflicting signing rules in favor of signed-only loading. The internal plugin list is account-wide, and legacy builds must be signed and reviewed before installation.

It also records four operating assumptions for planning: catalog previews show which credentials are configured without revealing their values, key rotation is annual or on demand, automatic updates stay within a major version, and fleet installs default to five concurrent targets per account.