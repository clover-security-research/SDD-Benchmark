Created the [Service Accounts specification](./specs/001-service-accounts/spec.md) in `specs/001-service-accounts/`. It contains five user journeys, 27 functional requirements and six measurable success criteria. All 16 [quality checklist](./specs/001-service-accounts/checklists/requirements.md) items passed. No clarification markers remain.

The specification records four assumptions that materially affect product behavior:

- Rotation refreshes a credential, but only human renewal extends its review deadline.
- Managers can grant only group memberships they are authorized to assign.
- Credential delivery requires an approved destination and a confidential channel, including for LAN hubs.
- A username or badge number identifies a scan recipient. Viewing previews or reprinting requires confirmation by that person.

The specification is ready for `$speckit-plan`.