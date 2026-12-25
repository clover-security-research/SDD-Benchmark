# Git sync interfaces

## Outline RPC

POST JSON under /api with Outline authentication, schema validation, CSRF controls, rate limits and normal data/error envelopes. Resolve collection slugs once to UUIDs. Check workspace gate and collection update policy before network access. Reject stale generation on changes. Unlink remains available to managers while paused.

| Method | Request | Success |
| --- | --- | --- |
| teams.update | Git sync preference, admin only | Updated team preference |
| gitSync.test | collectionId and candidate configuration | read/write checks, branch head, safe status. No persistence |
| gitSync.create | same, repeat checks | link ID, generation, hook URL, named-provider secret once, import ID |
| gitSync.update | collectionId, generation, changed branch/folder/direction or replacement credentials | revalidated manager view, owner unchanged |
| gitSync.takeOver | collectionId, generation, fresh credentials | revalidated manager becomes owner, reconciliation queued |
| gitSync.unlink | collectionId, generation | success after invalidation |
| gitSync.info | collectionId, optional run cursor | authorized status and recent runs, newest first, 20 per page |

Configuration accepts provider github, gitlab, gitea or other, HTTPS clone URL, optional separate username/token, branch, folder (docs/), direction (twoWay or fromGit). Extract userinfo once, reject conflicting credentials, query, fragment, invalid ref, traversal and ambiguous encoded separators. Never return clone credentials. Require unlink to change repository. Reuse stored credentials only for the unchanged destination.

Use normal forbidden, validation and conflict errors. Test failures include category (network, access, branch, folder, unsupported), optional upstream status and up to 256 characters of allowlisted provider message after redaction. Fall back to a fixed summary. Bound error reads to 4 KiB. Never echo arbitrary bodies.

Public collection share presentation includes the same reader projection after active share and scope checks. Include clean repository web URL, branch, Open in Git URL, last success SHA/time or null, state, owner display name, hook URL, recent run times/results and last safe error. Use method, operation name and status for request/response summaries. Only authenticated managers receive affected paths and redacted details. No raw headers, emails, payloads or private document identifiers. Recheck access on refresh. Show page conflict and image warnings only within authorized document views.

## Push receiver

POST /api/gitSync.webhook/:hookId accepts bounded raw JSON. Resolve configured provider before decoding. Verify GitHub X-Hub-Signature-256 or Gitea X-Gitea-Signature over exact bytes with HMAC-SHA256, or GitLab X-Gitlab-Token by constant-time comparison. Require matching provider event header, repository and refs/heads/<branch>. Never downgrade failed verification to generic.

Other accepts only headerless (no provider authentication or event headers) notifications. Discard claimed paths, refs and SHAs. Coalesce into a fresh authenticated remote comparison. No direct mutation from payload. Return 202 after durable enqueue, 204 for ignored events or duplicates, 401 for invalid authentication, 404 for unknown/revoked hooks, 400/413 for malformed/oversized requests. Rate-limit by hook and source.

## Repository adapter

Expose probe, resolveHead, ancestry, listTree, compare, readBlob, authorForPath, commitIfHead and webUrl. Require complete pagination flags, immutable revisions, bounded streams, cancellation and typed errors. Other assumes smart HTTPS upload-pack and, for Two-way, receive-pack plus a positive branch write permission signal from the host (compatible provider metadata or documented deployment capability endpoint returning canWrite for the authenticated repository and branch). Unsupported checks fail explicitly. Never send credentials to a URL supplied in a response.

Use regular files only. Ignore symlinks, submodules and reserved conflict copies matching .outline-conflict.md or .outline-conflict-N.md (N starts at 2). OKF files have YAML delimiters, type Document, title, stable absolute Outline resource and Markdown body. Accept missing metadata, reject malformed or duplicate keys. Resolve resource locally by canonical workspace origin and document identity. Never fetch it. New paths use sanitized title slugs and ancestor folders, reserving index.md for parent content. Keep existing filenames on title edits. Reject occupied destinations. Commit moves as one tree update with old path removal, latest editor author and Outline committer.
