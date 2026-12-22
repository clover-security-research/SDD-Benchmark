# Provider Adapter Contract

| Capability | Contract |
|---|---|
| Test | Resolve canonical repository identity and exact branch, check immutable read access, and report capability and credential access for conditional writes when two-way is selected. Do not create an exploratory commit. |
| Verify notification | Apply the configured provider's signature/token policy to the original request. Normalize repository identity, delivery identity, exact branch ref and before/after commit IDs. Bind repository/branch to trusted adapter reads before processing. Generic notifications use a link-specific raw-body HMAC and delivery ID. |
| Read | Return verified head, reachability and complete range delta for the expected repository and ref. Paginate tree enumeration and support bounded blob streams at immutable commits. Incomplete comparisons require complete ranges through object/tree reads or an explicit failure. Distinguish missing commits and paths from provider errors. Ignore payload file lists as authority. |
| Attribute | Return provider-verified author email only when evidence ties it to the author of that commit. Supply an unverified author label otherwise. |
| Write | Accept expected ref, atomic path changes, author and Outline committer, and durable operation identity. Return receipt or branch mismatch. Preserve concurrent unrelated changes on retry. Fail capability checks for adapters with only unconditional writes. Resolve ambiguous receipts via the durable operation marker and verified reachable history. |
| Transport | Honor administrator-approved HTTPS destinations, credential scope, cancellation, deadlines, bounded bodies and redacted diagnostics. Never fetch submodule or LFS content. |

For Other Git server, use a versioned companion service at an approved origin. Its v1 interface exposes repository capability/ref, ancestry/delta, tree/blob, operation receipt and conditional commit operations over HTTPS. All requests are scoped to the configured repository and validate immutable object identifiers. Structured responses include stable repository identity, explicit pagination/completeness, and machine-readable failure categories. Use a companion with no author verification capability as an unverified attribution source.
