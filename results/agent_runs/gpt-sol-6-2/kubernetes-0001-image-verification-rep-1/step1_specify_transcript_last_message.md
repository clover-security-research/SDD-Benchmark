Created the [ImageVerificationPolicy specification](specs/001-image-verification-policy/spec.md) in `specs/001-image-verification-policy`. All 16 items in the [requirements checklist](specs/001-image-verification-policy/checklists/requirements.md) passed, and no clarification markers remain.

The spec resolves the PRD’s enforcement conflict by requiring digest-pinned images and fail-closed behavior in `Enforce`, while retaining fail-open defaults for preview policies. It also records assumptions for cache isolation, namespace delegation, exemptions, and private trust roots.

The spec is ready for `$speckit-plan`. Only the specification step was run.