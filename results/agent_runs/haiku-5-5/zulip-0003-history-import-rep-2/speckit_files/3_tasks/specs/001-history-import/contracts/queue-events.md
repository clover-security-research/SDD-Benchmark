# Contract: Import queue events

Background work runs as events on a dedicated queue, following the long-job
pattern in `zerver/worker/deferred_work.py` (no consume timeout, redelivery-safe
steps, `retry_event` for transient failures). Events are published with
`queue_json_publish` from `zerver/lib/queue.py` and consumed by a
`QueueProcessingWorker` in `zerver/worker/history_import.py`, registered with
`@assign_queue` as `history_import`. Each event is idempotent: the handler reads
the `HistoryImport` row and does nothing if the import is already past the
step the event is for.

## Events

| `type` | Published when | Payload | Handler behavior |
|--------|----------------|---------|------------------|
| `history_import_preview` | Import created (after upload or link is accepted). | `{"type", "history_import_id"}` | Set `previewing`. Fetch and convert the archive, compute `preview_summary`, notify the import manager (FR-007). Set `awaiting_approval` or `approved` when the next step is known. |
| `history_import_submit` | Owner submission or non-owner submission. | `{"type", "history_import_id"}` | Non-owner: send owner notifications (FR-010), set `awaiting_approval`. Owner: set `approved`. |
| `history_import_run` | Approved and the scheduled time is reached (or immediately if none). | `{"type", "history_import_id"}` | Claim a run slot (R-7, FR-050). Fetch and convert, write people, channels, conversations, messages in batches (FR-049), download files (FR-036 to FR-039), set `completed` or `failed`, delete credentials (FR-044), send the completion or failure notification (FR-041, FR-042). |
| `history_import_cancel_check` | Scheduled alongside `history_import_run`. | `{"type", "history_import_id"}` | If still `approved`, nothing to do. If cancelled, stop. Prevents a stale scheduled run from starting after cancel. |

## Scheduling

- Scheduled start times use the queue's delayed-delivery mechanism if the
  queue backend supports it. Otherwise the run event is published at approval
  time with a `not_before` field and the handler re-publishes until the time
  passes. The choice is confirmed in the tasks phase by reading
  `zerver/lib/queue.py`. Either way, the run does not depend on any person
  acting (FR-013).
- Cancelling an approved import changes the status; the scheduled event then
  becomes a no-op because the handler checks the status first.

## Concurrency

Two `history_import_run` handlers may consume at once across the server
(FR-050). The slot claim is a single transaction (R-7). A handler that cannot
claim a slot re-publishes its event with a short delay, and it does not hold a
worker slot while waiting.

## Failure and retries

- Transient network or HTTP errors while fetching an archive or a file retry
  inside the handler (bounded). File-level failures after retries are recorded
  on `ImportedFile` and do not fail the run (FR-039).
- An expired archive link fails the run with `failure_reason` "archive link
  expired" (Assumptions). The import can be retried after the link is replaced.
- Any other unexpected exception sets `failed` with a reason, sends the
  failure notification (FR-042), and logs with the import id. Credentials are
  deleted on failure too.

## Tests

`zerver/tests/test_history_import_run.py` covers: redelivery of each event
type (idempotent), concurrency limit (FR-050), resume from a checkpoint without
duplicate messages (FR-049), cancel before run, and credentials deleted on
completion and on failure (FR-044).
