Created the [feature specification](./specs/001-workload-identity-federation/spec.md) in `specs/001-workload-identity-federation/`. All 16 [requirements checklist](./specs/001-workload-identity-federation/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The specification records five decisions that affect the PRD’s proposed behavior:

- The 60-second revocation requirement takes precedence over the 24-hour GitOps grace period.
- Each fresh token requires independent verification, even when its subject matches a previously verified token.
- Cross-namespace federation requires explicit approval from the target namespace owner.
- Operators control which groups, identity metadata and private issuer destinations teams may use.
- Namespace-readable diagnostics include the endpoint, HTTP status and a sanitized failure description. Raw upstream response bodies stay out of status.

Only the specification step ran. Latency and revocation figures remain acceptance targets for implementation.