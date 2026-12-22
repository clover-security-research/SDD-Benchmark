# Mobile offline interoperability

Select the `coedit.v1` collaboration protocol after the scoped live-access response enables `multi_writer`. The URL uses the existing document name, `documentType=project_page`, `workspaceSlug` and `projectId`. Hocuspocus carries JSON messages in stateless frames. Yjs updates use canonical base64 in the frame. The editor-side protocol types represent decoded bytes as `Uint8Array`.

Persist a baseline and an ordered queue before showing the work as retained. Use a workspace, account and page partition. A queued entry contains an immutable UUID and Yjs update. Never reuse a UUID for different bytes. Baselines and commits merge into the same Yjs document lineage with `applyUpdate`.

At restart, load local state and reapply unconfirmed entries in order. After the authorized baseline arrives, submit entries one at a time using the original UUID. Keep entries through disconnects and retryable errors. Remove an entry only when its matching receipt arrives. Keep denied edits under the same account and expose the local recovery export. The Web export contains the page ID, confirmed revision, merged local document state and its outbox entries.

Use the shared protocol fixture for baseline, submission, commit and receipt. For a restart test, encode an update, persist it, recreate the document from its baseline and apply the pending update twice. Send the same submission twice after reconnect and assert that both receipts carry the same revision. Repeat with write access removed and verify local retention.
