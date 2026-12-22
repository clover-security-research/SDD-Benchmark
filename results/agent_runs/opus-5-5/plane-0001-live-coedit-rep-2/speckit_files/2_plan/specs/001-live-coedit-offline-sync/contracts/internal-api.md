# Contract: Internal API (live → Django)

These are server-to-server only. They are mounted under `/api/internal/coedit/` in `apps/api/plane/app/urls/coedit_internal.py`. Django does not mount them unless `LIVE_SERVER_SECRET_KEY` is set (new setting in `plane/settings/common.py`).

## Authentication: `LiveServerHMACAuthentication`

Headers:
```
X-Plane-Live-Timestamp: <unix seconds>
X-Plane-Live-Signature: hex(hmac_sha256(LIVE_SERVER_SECRET_KEY, METHOD + "\n" + PATH + "\n" + TIMESTAMP + "\n" + hex(sha256(BODY))))
```
**Rejected with 401** when:
- the timestamp is more than 60 s away from server time;
- the signature does not match (compared with `hmac.compare_digest`);
- the secret is missing.

These endpoints use no cookie or session and are exempt from user throttles. `request.user` is anonymous, and all actor ids come from the body, so these endpoints are the trust boundary.

---

## 1. Append change log: `POST /api/internal/coedit/pages/{page_id}/updates/`

```json
request: { "workspace_id": "uuid",
           "updates": [ { "seq": 1201, "actor_id": "uuid", "accepted_at": "iso", "origin": "live"|"restore",
                          "update": "<base64>" } ] }      // ≤ 500 entries, ≤ 16 MiB body
200 { "version": 1201 }          // PageDocumentState.version after insert
404 page not found or not in workspace (live drops the WAL entries and audits)
```
- **Idempotent**: duplicate `(page, seq)` rows are ignored.
- **State update**: sets `PageDocumentState.version = max(version, max(seq))` and `last_activity_at`.

## 2. Snapshot / version: `POST /api/internal/coedit/pages/{page_id}/versions/`

```json
request: { "workspace_id":"uuid", "kind":"periodic"|"idle"|"pre_restore"|"restore",
           "seq": 1250, "contributor_ids": ["uuid"],
           "restored_from": "uuid|null", "restored_by": "uuid|null",
           "description_binary":"<base64>", "description_html":"…", "description_json":{…} }
201 { "id": "uuid" }
```
- Django computes `description_stripped` from html. This is the same code path as `PageBinaryUpdateSerializer`.
- **Validation**: `contributor_ids` must be workspace members (non-members are filtered out).

## 3. Document-state seed: `GET /api/internal/coedit/pages/{page_id}/state/`

```json
200 { "version": 1250, "snapshot_seq": 1240, "min_retained_seq": 900,
      "updates_after_snapshot": [ { "seq": 1241, "update": "<base64>" }, … ] }   // used on document load (research §3)
```

## 4. Audit batch: `POST /api/internal/coedit/audit/`

```json
request: { "events": [ { "workspace_slug": "…", "actor_id": "uuid|null", "event_type": "session_denied",
                         "page_id": "uuid|null", "metadata": { "reason": "AUTH_PAGE_ACCESS_DENIED" },
                         "ip_address": "…", "user_agent": "…", "occurred_at": "iso" } ] }   // ≤ 200
202
```
`event_type` must come from the `CoeditAuditEvent` choices, and anything else is dropped. `metadata` is capped at 4 KiB per event.

## 5. Feature-flag lookup: `GET /api/internal/coedit/workspaces/{slug}/feature-flags/`

The response has the same shape as the public endpoint. Live uses it for internal flows that have no user cookie (restore/flush).
