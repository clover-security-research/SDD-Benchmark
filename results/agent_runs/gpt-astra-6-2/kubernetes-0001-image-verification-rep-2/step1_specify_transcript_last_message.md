Created [spec.md](./specs/001-image-verification-policy/spec.md) in `specs/001-image-verification-policy/`. All 16 items in the [quality checklist](./specs/001-image-verification-policy/checklists/requirements.md) passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The spec resolves one material conflict in the PRD. Admission verifies the digest a tag identifies at submission time, but the tag can move before a node pulls it. The spec records that limit and identifies digest-pinned submissions as necessary for a runtime digest guarantee.

It also records assumptions for protecting mandatory bindings and exemptions, isolating cached decisions across tenants, and deduplicating warnings within each request.