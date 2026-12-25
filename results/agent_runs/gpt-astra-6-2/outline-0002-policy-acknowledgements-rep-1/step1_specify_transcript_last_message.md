Created the [Policy Acknowledgements specification](specs/001-policy-acknowledgements/spec.md) in `specs/001-policy-acknowledgements/`. All 16 [quality checklist](specs/001-policy-acknowledgements/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The specification records four decisions that resolve conflicts in the PRD:

- **Withdrawal** ends the request immediately and preserves existing evidence for seven years.
- **Evidence exports** include the exact revisions people acknowledged alongside the export-time policy PDF.
- **Email confirmation** stays passwordless and requires an explicit action after opening the link, so automated previews cannot record attendance.
- **Audience access** is checked before sending. If the requester cannot grant a required share, nobody receives access or an invitation.