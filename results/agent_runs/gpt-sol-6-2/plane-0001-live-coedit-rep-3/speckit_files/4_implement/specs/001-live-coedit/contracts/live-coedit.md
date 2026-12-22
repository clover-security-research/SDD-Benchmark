# Live Co-edit Interface Contracts

Names below describe proposed operations. Reuse existing routes for page access, collaboration, version list/detail and PDF. Resolve workspace, project and page scope before returning content. Apply the effective rollout phase on every entry point, including background jobs.

## Live session and durable sync

- Extend the Django page `live-access/` decision with read/write, effective phase and permission revision. Bind the session to the authenticated principal and canonical page scope. Expired credentials require reauthentication.
- On the existing Live collaboration socket, authorize before initial state or awareness delivery. Gate Yjs frame handling before it mutates the shared document. Submit updates through a typed envelope containing update ID and binary Yjs update. Reject malformed or over-limit frames before mutation.
- Serialize mutations with the page head lock and revalidate credentials and permission revision at the decision boundary. A successful receipt includes update ID and committed sequence and is emitted only after PostgreSQL commit. A repeated authorized submission returns the original receipt. Redis broadcasts committed sequences. The receiver fills sequence gaps from durable storage before delivering later events.
- A write downgrade keeps read delivery and refuses submissions. Loss of read closes the session and removes awareness. Discard queued outgoing data on invalidation. Apply the same access fence across replicas and recheck before delivery so a missed notification cannot extend access.
- UI displays pending, synced and blocked states. A lost receipt, restart or interrupted upload leaves unconfirmed updates on the originating device. Reauthentication or restored access permits replay.

## Awareness and embeds

- Member awareness carries session display name, avatar and optional relative positions or section. Join returns the current list and recent join/leave events. Heartbeats renew leases, disconnect removes the session, and expiration handles abrupt loss. Published responses expose only an integer count of active viewers.
- A reference node contains its source kind and composite page/block or issue identifier. Reader responses return projected content or a single neutral placeholder. An open reader receives a dependency invalidation and refetches with current access. Apply the same traversal and contextual source checks in preview, Portal, Vault and PDF. Publication resolution starts from the authorized published revision. Do not share resolved content across access contexts.

## Version history

- Keep existing version GET list/detail routes. Add POST on the existing client’s `versions/{versionId}/restore/` path with an operation UUID. Read access permits preview. Write access permits restore. Return the new version ID and committed head on success.
- Under the shared writer lock, capture pre-restore state, apply a scoped CRDT body diff, save the restore version and publish through the commit stream. Later queued edits merge into the same CRDT lineage. Retrying the operation UUID returns the original authorized outcome.

## PDF

- Extend Live’s POST `/pdf-export/`. Resolve the effective context server-side from the member session or trusted Portal/Vault integration. Select and pin the authorized revision at job start. Recheck before delivery, including permissions for included sources and assets. Return PDF bytes with the existing download headers.
- Accept the default layout or an authorized enterprise template revision with cover, header, footer and section styles and title/date/author fields. Invalid or timed-out templates return a typed error with default-layout retry. Unavailable or disallowed media renders as a placeholder. Reuse existing image handling with approved source and access checks.

## Mobile catch-up

- Add a page-scoped HTTP GET `catch-up/` on the Django page route with an opaque checkpoint and optional bounded page size. Authorize read before interpreting the checkpoint. Capture a target head, return ordered updates strictly after the supplied checkpoint through the returned checkpoint, and report whether another request is needed through that target head.
- Return a typed `refresh_required` outcome for unusable checkpoints, with a reference to the authorized full baseline operation. Full baseline returns the page state and its checkpoint atomically. Use a fresh baseline plus the local pending queue for recovery. Read denial returns neither content nor a checkpoint.
