# Contract: Token Formats and Authentication

- **Static token**: opaque 32-byte hex secret. HTTP Basic: user = account id (`folder/path/name`), password = secret; or `Authorization: Bearer <secret>` with account implied by the hash lookup.
- **Exchanged token**: `sa1.<payload>.<mac>`; bearer only. Payload fields: `tid, acc, rule, prov, run, iat, exp`. MAC = HMAC-SHA256 with the controller confidential key.
- Validity = valid MAC ∧ `exp` not passed (capped by current max lifetime) ∧ account enabled ∧ rule exists ∧ `tid` not revoked.
- Authorization = current account grants ∩ rule *Limit to*; allow-listed permissions only; item at/below a granted folder; Overall/Read at root; never global permissions.
