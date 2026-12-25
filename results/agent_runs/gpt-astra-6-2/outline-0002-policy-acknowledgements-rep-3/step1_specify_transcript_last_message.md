Created the [Policy Acknowledgements specification](specs/001-policy-acknowledgements/spec.md) in `specs/001-policy-acknowledgements/`. All 16 [quality checklist](specs/001-policy-acknowledgements/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The spec records four decisions that resolve conflicts in the PRD:

- Opening a forwarded email alone cannot record an acknowledgement. Recipients can still confirm without signing in.
- Withdrawal ends the request immediately and preserves its evidence for at least seven years.
- An evidence export includes the exact revisions people acknowledged alongside the export-time policy.
- A policy pack counts as confirmed when every chapter is complete. Owners can see partial progress by chapter.