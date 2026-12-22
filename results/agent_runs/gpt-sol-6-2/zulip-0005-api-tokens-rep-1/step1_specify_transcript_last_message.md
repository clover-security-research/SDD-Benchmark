Created the [API Tokens & Connected Apps specification](specs/001-api-tokens-apps/spec.md) in `specs/001-api-tokens-apps`. All 16 items in the [requirements checklist](specs/001-api-tokens-apps/checklists/requirements.md) passed, and all clarification markers were resolved.

The spec records the beta decisions: a minimum rotation interval of one day, browser-based connection on mobile, the **Connected apps** label, and a single `messages:send` scope. It also specifies credential-free receipts, server-operator approval for private rotation destinations on self-hosted deployments, and explicit consent from the token owner before expanding an existing connection.

The specification is ready for `$speckit-plan`.