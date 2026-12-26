# Contract: Audit Trail Export

UTF-8 JSON Lines, `application/jsonl`. The first line is a header, the last a signature, and each line between is one entry in ID order.

```json
{"type": "header", "format_version": 1, "organization": {"id": 2, "name": "…", "url": "…"}, "exported_at": "…", "exported_by": {"user_id": 15, "full_name": "…"}, "filters": {"matter_id": "LIT-2027-014"}, "chain": "<hex>"}
{"type": "entry", "id": 901, "event_type": "hold_placed", "event_time": "…", "actor": {"type": "user", "user_id": 15, "full_name": "…", "email": "…"}, "token": null, "ip_address": "203.0.113.9", "matter_id": "LIT-2027-014", "object": {"type": "legal_hold", "id": 7}, "custodians": [{"user_id": 41, "full_name": "…", "email": "…"}], "details": {}, "outcome": "success", "chain": "<hex>"}
{"type": "signature", "entry_count": 1, "algorithm": "ed25519", "key_id": "…", "signature": "<base64>"}
```

- `chain` = SHA-256 of the previous line's `chain` (empty for the header) followed by this line's JSON without `chain`, serialized with sorted keys and no extra whitespace.
- `signature` covers `entry_count`, `key_id` and the last `chain`, joined by `\n`.
- The public key comes from `GET /api/v1/compliance/audit_signing_key` on the organization's server. Auditors should fetch it themselves rather than accept it with the file.

Altering, removing, reordering or truncating lines breaks the chain or signature. The filters are in the signed header, so a filtered file cannot be presented as complete. The documentation includes a short standalone verification script, which is run in the test suite.
