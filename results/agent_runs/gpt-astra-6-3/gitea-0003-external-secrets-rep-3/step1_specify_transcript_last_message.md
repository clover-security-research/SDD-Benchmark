Created and validated the feature specification using `speckit-specify`.

- **Feature directory:** `specs/001-actions-external-secrets/`
- **Specification:** [spec.md](specs/001-actions-external-secrets/spec.md)
- **Quality checklist:** [requirements.md](specs/001-actions-external-secrets/checklists/requirements.md)
- **Validation:** All 16 checks passed. No unresolved clarification markers.

The specification records assumptions covering AWS Secrets Manager as the initial cloud backend, job-scoped caching, immediate invalidation, backend identity enforcement, and opt-in passthrough.

**Ready for `$speckit-plan`.** No subsequent Spec Kit steps were performed.