Created the **Audit Log & Compliance Streaming** specification.

- **Feature directory:** `specs/001-audit-streaming/`
- **Specification:** [spec.md](specs/001-audit-streaming/spec.md)
- **Quality checklist:** [requirements.md](specs/001-audit-streaming/checklists/requirements.md)

All 16 checklist items passed. No clarification markers remain.

The specification records these assumptions:
- Default retention of 180 days.
- Hash chaining enabled by default.
- Independent site and organization streams.
- Privileged service-account actions remain auditable.
- Confidentiality takes precedence over verbatim request capture.

**Ready for `$speckit-plan`.** No subsequent Spec Kit steps were run.