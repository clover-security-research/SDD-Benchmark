Created the [feature specification](./specs/001-workload-identity-federation/spec.md) in `specs/001-workload-identity-federation/`. All 16 [quality checklist](./specs/001-workload-identity-federation/checklists/requirements.md) items passed. No clarification markers remain.

The specification records three decisions that affect the trust model. Each target team explicitly consents to cross-namespace access and identifies the permitted subjects. Each fresh token requires independent verification, even for a previously authenticated subject. Deleting a ServiceAccount revokes its federated identity within 60 seconds, taking precedence over the proposed 24-hour GitOps grace period.

Ready for `$speckit-plan`.