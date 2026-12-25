# Contract: Events

Defined as Pydantic models in `zerver/lib/event_types.py`, verified by `tools/check-schemas`.

- `held_message` op `add | update | remove`: sent only to the sender (own item; includes status label `waiting|in_review`; rejection reason on `remove` with `resolution`) and, for `add`/`update`/`remove` of full content, only to users who are currently reviewers of the item's channel or hold its claim.
- `review_queue` op `update_count`: counts only, to reviewers.
- Stream property update events for the new settings, following existing `stream` `update` events.
- No `message` event is sent for a held message to anyone; the normal `message` event fires on approval.
- Reviewer-status changes (becoming or ceasing to be a reviewer) produce `review_queue` events so the entry appears/disappears (FR-020).
