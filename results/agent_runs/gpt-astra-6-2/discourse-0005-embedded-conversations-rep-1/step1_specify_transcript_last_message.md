Created the [Embedded Conversations specification](./specs/001-embedded-conversations/spec.md) in `specs/001-embedded-conversations/`. It covers all five PRD flows and is ready for `$speckit-plan`. All 16 [quality checklist](./specs/001-embedded-conversations/checklists/requirements.md) items passed, and no clarification markers remain.

The specification records decisions on all four open questions. Existing embed sessions survive routine key rotation until expiry, moderation notices say “the moderators”, initial feed imports skip pagination, and the WordPress checkbox belongs in the existing plugin.

It also resolves three consequential PRD conflicts. Linking an existing account requires trusted identity proof, moderation authority follows the host’s articles even in a shared category, and commenter exports exclude email and IP addresses.

Only the specification step ran. Repository lint could not run because Ruby was unavailable.