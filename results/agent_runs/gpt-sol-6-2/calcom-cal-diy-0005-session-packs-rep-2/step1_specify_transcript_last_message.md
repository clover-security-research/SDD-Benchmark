Created the [Session Packs specification](specs/001-sell-session-packs/spec.md) in `specs/001-sell-session-packs`. All 16 checks in the [specification quality checklist](specs/001-sell-session-packs/checklists/requirements.md) passed, and no clarification markers remain.

The spec resolves two PRD conflicts by requiring account-free email verification before clients can view or spend a pack, and by guaranteeing session capacity before accepting a booking. It also defers coupons and per-member caps, limits pack labels to Cal.diy and booking emails, and removes archived packs from public listings immediately.

The feature directory is registered in `.specify/feature.json` and ready for `speckit-plan`. Only the specification step was run.