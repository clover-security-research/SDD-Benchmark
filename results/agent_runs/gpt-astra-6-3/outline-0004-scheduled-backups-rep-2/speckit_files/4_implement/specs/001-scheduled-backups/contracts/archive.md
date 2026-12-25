# JSON v2 ZIP contract

Join normalized destination prefix, schedule prefix (otherwise frozen slug) and UTC YYYY-MM-DDTHH-mm-ssZ.zip. Reject absolute paths, empty interior segments, dot segments, backslashes, encoded separators and control characters. Use create-only PUT or conditional multipart completion. Abort unfinished parts on failure. Count emitted compressed bytes including final directory, cancel streams on overflow and report configured limit. Never treat uncertain completion as success without reconciliation.

| Entry | Contents |
|---|---|
| metadata.json | Existing JSONExportMetadata adapted to exportVersion 2, app version, UTC createdAt and nullable creator attribution. |
| collections/{uuid}.json | CollectionJSONExport extension with original collection ID, ordered hierarchy, page UUIDs, urlId, titles, content, parent IDs and scoped attachment records including original ID, media type, size and optional file path. |
| files/{attachmentId} | Raw bytes once per authorized included attachment. Do not follow external references. |
| manifest.json | UTF-8 JSON with teamId, scheduleId, runId, createdAt and payload array sorted by path containing path and lowercase hex SHA-256 of uncompressed bytes for every preceding entry. |
| manifest.sig | Base64 HMAC-SHA256 over exact manifest bytes using the original team's signing key. Neither signing entry inventories itself. |

Stream with AttachmentHelper.addToArchive extended for digest accounting and cancellation. Write signing entries after all payload hashes settle. During recovery bind inspection and execution to identical staged bytes. Validate ZIP paths, duplicates after normalization, entry types, schema, unique IDs, acyclic hierarchy, reference boundaries and exact inventory. Reject links, encrypted entries and unsupported formats. Apply ZipHelper entry count, per-file and aggregate limits during reads, including discarded entries. Start with 100,000 entries, 64 MiB per JSON, binary limit equal to archive cap and expanded total twice cap, configurable with disk reservations. Enforce compatible limits on production too.

Verify with workspace key and constant-time comparison before any import. A missing signing component, mismatched workspace, inventory, signature or digest yields “This archive was changed after it was created”. Both absent permits only schema-valid legacy JSON as “Created outside Scheduled Backups” and new IDs. Never downgrade signed v2 on verification failure.

Before writes validate all selected page IDs and URL identifiers against live and deleted records. Reject conflicting owners or addresses generically. Restore by UUID, preserving live URLs and original identifiers on recreation. Reuse attachment IDs only with current authorization and proven selected-page association. For absent records stage verified files under new IDs and rewrite selected references. Missing optional bytes without a declared payload produce explicit omissions and partial outcome. Missing inventoried bytes always fail. Fresh copies remap internal references and cannot inherit access through embedded IDs.
