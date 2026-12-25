Created the [Policy Acknowledgements specification](./specs/001-policy-acknowledgements/spec.md) in `specs/001-policy-acknowledgements/`. All 16 [quality checklist](./specs/001-policy-acknowledgements/checklists/requirements.md) items passed. No clarification markers remain, and the specification is ready for `$speckit-plan`.

The specification records three decisions that affect how teams can trust the evidence:

- Withdrawing a request stops reminders and removes active assignments while preserving attestations for seven years.
- Exports include both the policy at export time and the exact revisions people confirmed.
- Email confirmation remains passwordless. On a shared or unrecognized device, the recipient must prove access to the originally addressed mailbox before confirming.

Only the specification step was performed.