# Scheduled backup ZIP and recovery contract

## File layout

| Entry | Contents |
|---|---|
| `metadata.json` | Outline version, exportVersion 2, creation time, nullable initiator and a scheduledBackupFormat marker set to 1. Automated runs need no live creator. |
| `<collection filename>.json` | One root file per collection using the collection, documents and attachments maps in `server/types.ts`. Preserve the ordered navigation tree, original IDs, URL IDs, parent IDs and ProseMirror data. Disambiguate names after filename serialization and reserve both metadata and manifest names. |
| Attachment keys | Map each referenced attachment ID to its descriptor even when binary inclusion is off. Write an included binary once per distinct key across the ZIP. A failed fetch for a promised binary fails the backup. |
| `manifest.json` | UTF-8 JSON containing formatVersion 1, workspaceId, scheduleId, runId, runAt (UTC ISO 8601), objectPath (complete bucket key), includeAttachments, collections (ID and JSON path), and files (path, uncompressed byte length and lowercase hexadecimal SHA-256 for every payload including metadata). The two manifest files are outside the payload inventory. |
| `manifest.sig` | Exactly 64 lowercase ASCII hex characters encoding HMAC-SHA256 over the exact stored manifest bytes. |

Use Node’s crypto library. Derive a 32-byte key using HKDF-SHA256 with the hex-decoded server SECRET_KEY as input, lowercase workspace UUID in UTF-8 as salt, and UTF-8 `outline/scheduled-backups/manifest/v1` as context. Use the authenticated workspace identity. Compare decoded fixed-length signatures with timingSafeEqual. Preserve the server secret and workspace identity for disaster recovery. Rotation requires keeping an explicitly configured verification key until its archives expire.

## Writer and reader compatibility

The current writer in `server/queues/tasks/ExportJSONTask.ts` emits exportVersion 1. Share collection serialization while passing explicit workspace-authorized source IDs and current trees to the backup writer. Capture the tree and page data against a single consistent database snapshot, spool bounded collection JSON, and stream referenced attachment bytes through digest and ZIP writers. Preserve existing manual export behavior. Limit emitted ZIP bytes through finalization, abort failed multipart uploads and dispose of temporary files on cancellation or error.

A reader must reserve manifest filenames before the root JSON loop in `server/queues/tasks/JSONAPIImportTask.ts`. Read ordinary structurally valid Outline JSON exports including existing v1 fixtures. Require signature verification when either manifest file, the metadata marker or a known scheduled run identifies a backup. Treat unsigned imports as user-supplied data throughout. Label them “Created outside Scheduled Backups”.

## Verification before restore

1. Capture one immutable object version or spool the input once to restricted scratch storage. Inspect and restore from those same bytes. A destination picker cannot authorize raw download of a multi-source ZIP.
2. Extend the strict read path of `server/utils/ZipHelper.ts` to reject unsafe paths rather than silently skipping them. Reject duplicate or alias paths, ambiguous inventories, traversal, malformed references, cycles and inconsistent document/tree identities. Bound entry count, uncompressed bytes per entry, cumulative bytes actually read and buffered JSON separately. Stream binaries, including those outside the selected subtree, through verification. The input archive limit applies as bytes arrive.
3. Verify the manifest signature and the exact inventory, lengths and digests. For destination reads match the signed object key and known run identity. Missing signing material, extra or absent payload and verification mismatches in signed archives yield “This archive was changed after it was created”. No collection, page, revision or attachment writes precede complete verification.
4. Use the archived collection IDs when checking current source rights. Redact inaccessible collection names and documents even from previews. Before committing, recheck source and target permissions and every selected ID collision, including soft-deleted objects. Return a generic conflict for inaccessible records. Unsigned upload possession allows import of its bytes only.

## Recovery modes

**As new.** Use existing JSON import allocation and reference rewriting for the selected tree. Resolve the new collection’s access using current creation policies. Strip archived ACLs and actor privileges. Create fresh collection, page and URL IDs. An authorized attachment may be reused if permitted, otherwise allocate a fresh attachment from included bytes. Never resolve an unsigned attachment reference into an inaccessible live attachment.

**In place.** Restore one source to one active eligible target. Expand page selections through descendants, deduplicate overlaps and plan the merge before writing. Match original page UUIDs including trashed records. Reject cross-workspace page or attachment UUID collisions, conflicting URL IDs, inaccessible attachments, and moves without management rights on both collections. Preserve an existing page’s identity and original links. Recreate missing pages with their archived UUID and URL ID. For omitted files, reuse accessible existing attachment IDs and report remaining missing references. Publish a restored missing binary under an application-generated storage key with its original ID only after authorization and successful staging.

Acquire collection and document locks in consistent ID order and validate against locked state in a transaction. Save an explicit pre-change revision for each changed existing page. Store enough placement information alongside revisions to undo parent, order and cross-collection changes as well as title and content. Use normalized trailing paragraphs and DocumentHelper.applyToState with the row locked through save. Use per-document context events to refresh search and active collaboration after commit. Merge restored nodes at archived sibling anchors, keeping later-created and unselected siblings in relative order. If a selected subtree root’s archived parent is absent from the target, attach it at the target root. Preserve unaffected descendants when moving or reviving a selected parent. Do not replace the entire stored tree with the archive’s tree.

During preflight and staging, publish phase-specific processed/total counts through the run so the dialog advances even during a large atomic restore. Mark counts as committed only after the content transaction succeeds. The run records verification status, committed page and attachment counts, missing-file count and a completion link. Stage verified files privately and clean up unreferenced staging objects on failure. Record recovery completion with the content commit and make retries idempotent by run ID to avoid duplicate revisions, new copies or progress increments.
