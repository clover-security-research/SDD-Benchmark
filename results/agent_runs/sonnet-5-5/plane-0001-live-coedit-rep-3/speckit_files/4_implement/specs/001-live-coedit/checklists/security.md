# Security Review: Live Co-edit

Review of the implementation against the spec's security requirements. Evidence is the automated tests named below; nothing was run against a live multi-node deployment.

| Area | Result | Evidence |
|---|---|---|
| No email in awareness | PASS: server-side allow-list `{user:{name,color,avatar}, section, cursor, selection}` | `apps/live/tests/unit/presence.test.ts` |
| No page content in audit metadata | PASS: forbidden keys are scrubbed server-side | `plane/app/views/page/coedit_audit.py`, `test_coedit_audit.py` |
| Uniform 404 / placeholder | PASS: `live-access`, `changes`, embeds (`unavailable` carries no other keys) | `test_live_access`, `test_page_changes`, `test_embeds_resolve` |
| Attribution never payload-claimed | PASS: session `userId` only | `offline-replay.test.ts`, `test_page_update_log.py` |
| Revocation ≤ 60 s | PASS (fake timers): 30 s jittered revalidation + `capability_changed` push | `coedit-revocation.test.ts`, `force-close-handler.test.ts` |
| Image SSRF | PASS: private/loopback/link-local/metadata IPs, DNS pinning, redirect re-validation, size/MIME/count limits | `pdf-image-fetch.test.ts` |
| Template safety | PASS: token + style allow-list, no URLs, ≤64 KB, no eval; server mirror validation | `pdf-template.test.ts`, `test_export_template.py` |
| Rate / size limits | PASS: 4413 / 4429 closes, export pool limits | `capability-guard.test.ts`, `rate-limit.test.ts`, `pdf-export-limits.test.ts` |
| Flag off | PASS: new endpoints 404, base extensions unchanged | `coedit-flag-off.test.ts`, `test_coedit_flag_off.py` |

## Residual risks / follow-ups
- Django signals do not fire for bulk `QuerySet.update()` on members/pages; the 30 s revalidation still bounds revocation.
- Snapshot contributors only cover users connected to the node taking the snapshot.
- `restore` / `apply-update` need the document loaded on the receiving node (409 otherwise).
- Multi-node Redis rate counters and Redlock were tested with fakes only.
