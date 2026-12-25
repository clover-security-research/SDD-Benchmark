Created the [Email to Outline specification](./specs/001-email-to-outline/spec.md) in `specs/001-email-to-outline/`. All 16 items in the [quality checklist](./specs/001-email-to-outline/checklists/requirements.md) passed. No clarification markers remain.

The spec records how it resolves the PRD’s privacy and forwarding requirements. Cross-collection appends require read access to the destination page, original messages inherit page permissions, and forwarded sender identity relies on a trusted provider or relay.

It also resolves all five open product questions. Replies reopen resolved threads, titles retain `Re:` and `Fwd:`, and successful filings and appends always send confirmations. Mailing-list archiving and per-collection templates are deferred.

The specification is ready for `$speckit-plan`.