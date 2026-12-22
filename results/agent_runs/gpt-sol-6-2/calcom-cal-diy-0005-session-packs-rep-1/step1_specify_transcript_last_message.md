Created the [Session Packs specification](specs/001-sell-session-packs/spec.md) in `specs/001-sell-session-packs/` and registered the directory with Spec Kit. All 16 [requirements checklist](specs/001-sell-session-packs/checklists/requirements.md) items passed. The draft has no unresolved clarification markers and is ready for `$speckit-plan`.

The specification records these decisions:

- Launch excludes coupons and per-member caps. Archiving removes public listings immediately, and calendar descriptions omit pack details.
- Buyers and members verify control of their email before viewing or spending a pack. Only the buyer can change membership.
- Booking must secure session capacity before acceptance to prevent concurrent overspending. Final accounting can finish afterward.

The checkout has a detached HEAD, so the spec leaves the feature branch pending assignment.