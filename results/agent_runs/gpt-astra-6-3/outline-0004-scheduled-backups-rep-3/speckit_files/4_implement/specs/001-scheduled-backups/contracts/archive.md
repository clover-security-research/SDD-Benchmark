# ZIP and recovery contract

## Production

Write destinationPrefix/(schedulePrefix or frozen slug)/YYYY-MM-DDTHH-mm-ssZ.zip in UTC, omitting empty leading prefix. Reserve the key before transfer. Stream with cancellation and input error forwarding through AttachmentHelper.addToArchive, SHA-256 transforms and a compressed byte counter. Abort multipart on error or configured overflow. Use conditional PUT or conditional multipart completion. Confirm object identity and size before marking complete. Reconcile uncertain responses against run identity and signed inventory. Never overwrite on collision.

After publication, order confirmed catalog entries for this schedule and current physical folder oldest first. Delete excess only with matching version or conditional identity. Preserve unrelated and replaced objects. Record failed cleanup separately and retry on next success.

| Entry | Content |
| --- | --- |
| metadata.json | Existing metadata with exportVersion 2, application version, ISO createdAt, nullable creator attribution for automatic work and scheduled provenance including runId for backups only. |
| One unique collection JSON per collection | CollectionJSONExport with collection.id, documentStructure, documents keyed by original UUID including urlId, title and content, attachments keyed by original UUID with archive key and file metadata. |
| Attachment keys | Exact referenced binary files once each when enabled. Keep authorized records when omitted. Never dereference external links. |
| manifest.json | UTF-8 JSON with formatVersion 1, workspaceId, scheduleId, runId, keyId, runAt and files sorted by path, each with path and lowercase hex sha256 of uncompressed bytes. Include every payload exactly once. |
| manifest.sig | Lowercase hex HMAC-SHA256 over exact manifest bytes using the workspace key. Only the manifest and signature are outside the inventory. |

Ordinary Settings export omits signing entries and scheduled markers. Accept existing v1 and additive v2 through shared parsing. Test scheduled ZIP compatibility with ordinary JSON import.

## Verification and application

1. Pin source bytes. Reject duplicate or ambiguous normalized paths, absolute paths, traversal, links, encrypted entries, malformed ZIPs and unsupported schemas. Enforce entry count, per-entry, aggregate expanded and input limits while streaming, including metadata, with separate bounded JSON parsing. Validate unique identities, references and acyclic trees.
2. Require both signing files whenever either exists or provenance is scheduled (catalog, marker or known run). Resolve signing key within authenticated workspace and compare fixed-length signatures in constant time. Require exact inventory equality and recompute all hashes before either mode. Fail closed with “This archive was changed after it was created” on integrity failure. Unknown unsigned uploads display “Created outside Scheduled Backups” and verification unavailable. Never infer ownership from their IDs.
3. Validate selected sources and default targets to existing originals. Lock target collections, affected documents including paranoid records, ownership and permission rows in deterministic order. Recheck access, identity collisions, URL claims and attachment provenance across the full selection before mutation. Fail generically on foreign or restricted claims. Unsigned in-place requires independent persisted workspace and scope evidence for every identity. Absent identities require verified provenance. Reject conflicts even for admins across teams.
4. For new copies allocate fresh collection, document and attachment identities, remap internal references and use normal import defaults. For in-place reuse authorized matching attachments, stage missing included files and remap their references. Report omitted unavailable files without linking unrelated records. Clean uncommitted staged files on failure.
5. In one transaction revive deleted records, recreate verified missing pages with original IDs and URL IDs, snapshot undo revisions, normalize with withTrailingNode and update locked collaborative state via DocumentHelper.applyToState. Merge restored siblings in archive order while retaining unmatched nodes and their relative order. Preserve existing relationships, use contextual saves and commit counts and completion with content. Dispatch search and collaborator refresh after commit.
