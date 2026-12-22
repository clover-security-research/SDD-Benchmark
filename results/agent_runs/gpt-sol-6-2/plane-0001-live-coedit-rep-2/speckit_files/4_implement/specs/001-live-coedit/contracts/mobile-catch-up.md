# Mobile HTTP catch-up

Call `GET /api/workspaces/{slug}/pages/{pageId}/changes/` with the current user session. Pass the last successfully applied response token as `resume`. A token represents exactly the revision returned with that batch. Apply the batch idempotently, then persist the token with the merged state. Follow `more: true` using the new token.

A missing or expired scoped token returns `mode: "baseline"`. Merge its base64 Yjs state into the local document and keep any pending submissions. When compaction removed the next update, the endpoint also returns a baseline. Unknown or foreign tokens return `400 invalid_resume_token`. Reauthorize on every request. A revoked grant receives no updates.

The catch-up fixture contains Yjs updates for a baseline paragraph and its subsequent edit. Its token strings are placeholders for the signed API tokens. Request an initial baseline, submit two edits over the WebSocket, resume incrementally, apply each response twice, then compare the merged document with a fresh baseline. Advance the retention clock and repeat after revoking the reader.
