Created the [feature specification](./specs/001-api-tokens-connected-apps/spec.md) in `specs/001-api-tokens-connected-apps/`. It covers five user journeys, 21 functional requirements, and six measurable outcomes. All 16 [quality checklist](./specs/001-api-tokens-connected-apps/checklists/requirements.md) items passed. No clarification markers remain.

The specification records four beta decisions: whole-day rotation intervals, browser-based mobile consent, the **Connected apps** label, and a single `messages:send` scope. It also resolves the conflict between email receipts and one-time secret disclosure: the emailed `zuliprc` uses a placeholder, while the issuance download contains the usable secret.

For delegated connections, expanding access or redirecting a replacement credential requires the token owner’s consent. Internal rotation destinations and redirect targets require operator authorization.

The specification is ready for `$speckit-plan`.