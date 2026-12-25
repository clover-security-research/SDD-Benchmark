# Research decisions

| Decision | Rationale and checkout evidence | Alternatives considered |
|---|---|---|
| Native group with separate resource and status strategies | The storage provider pattern in `pkg/registry/storagemigration` supports discovery, normal REST semantics and subresources. Server-side create must authorize and bind even for apply and dry-run. | CRDs and an external replicator would introduce a separate installation and admission lifecycle. |
| Bind local pulls once by UID | A live authorized lookup at creation permits current grants to take effect immediately. A cached selector or a name-only pointer could bind stale authority. The binding disappears with the import. | Rechecking membership on every local rotation would break delisted subscribers. |
| Protect namespace policy through mandatory write validation | Both components parse the same operator policy. Apiserver protects transitions to/from selector labels, consent and provisioning annotations across all namespace write verbs, including initial creation. | Tenant-editable labels cannot convey owner or destination authority. |
| Explicit destination adoption authority | Record the authorized existing target UID at admission for pull. For push, require destination administrator approval bound to the export and target identities. Metadata consent to create new copies is insufficient to overwrite data. | Delete/recreate causes an identity and availability gap. |
| Controller descriptor and independent queues | The descriptor and root CA publisher in this checkout provide gated startup and namespace reconciliation patterns. Keeping rotation, remote refresh and discovery on separate queues avoids a ten-minute rotation delay. | Full-cluster scans on every source change grow with unrelated namespaces. |
| Authenticate a dedicated controller principal per peer | Existing TokenRequest storage and the apiserver JWT authenticator support short-lived credentials and issuer/audience checks. A restricted authenticated controller can attest its import's namespace. | A tenant-supplied cluster ID, namespace header or CA cannot establish trust. |
| Acknowledge remote writes separately from fetch | Only the receiving controller knows that the target write succeeded. Retry acknowledgement independently after persisting local success. | Counting downloads as successful deliveries would hide destination write failures. |
| Reuse generic kubectl commands | Discovery, structural schemas and generic describe support manifests, status inspection and GitOps. | A new imperative CLI would duplicate declaration fields. |

These decisions resolve the alpha design choices for the planning phase. Configuration names and the wire shape below are proposed for implementation.
