Created the [Directory Sync specification](specs/001-directory-sync/spec.md) in `specs/001-directory-sync/`. All 16 [quality checklist](specs/001-directory-sync/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

Three decisions qualify the PRD:

- The 60-second offboarding deadline applies to interactive access. Existing API keys and OAuth authorizations retain the explicit 14-day handover window unless revoked earlier.
- Cross-workspace sync requires a shared allowed domain **and** approval from both workspace admins.
- Sync logs and downloads preserve diagnostic fields and value shapes while redacting credentials, including bearer tokens and passwords.

The specification also resolves all four open questions. Reactivation uses current directory memberships, provider badges appear only in management views, group names over 255 characters are rejected, and Member is the default role on every plan.