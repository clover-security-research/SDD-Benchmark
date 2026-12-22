Created [spec.md](specs/001-workload-identity-federation/spec.md) in `specs/001-workload-identity-federation` and registered it in [.specify/feature.json](.specify/feature.json). All 16 [quality checklist](specs/001-workload-identity-federation/checklists/requirements.md) items passed, and no clarification markers remain.

The spec records the decisions that resolve the PRD’s conflicts. Cross-namespace delegation requires destination consent, mapped groups require operator authorization, and issuer fetches follow operator-approved network policy. Diagnostics use sanitized metadata. Verification reuse preserves token-specific checks, and the 60-second revocation target takes precedence over the proposed GitOps grace period.

Ready for `speckit-plan`. Only the specification step was run.