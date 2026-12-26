Created the [feature specification](./specs/001-api-tokens-apps/spec.md) in `specs/001-api-tokens-apps/`. It contains five user journeys, 18 functional requirements, and six measurable outcomes. All 16 items in the [quality checklist](./specs/001-api-tokens-apps/checklists/requirements.md) passed. No clarification markers remain.

The specification records four beta decisions: daily minimum rotation, browser handoff on mobile, **Connected apps** naming, and a single `messages:send` scope. It also resolves the conflict between receipt emails and one-time secret disclosure: the email includes a `zuliprc` with a key placeholder, while the complete file is available only at issuance.

The specification is ready for `$speckit-plan`.