# Planning Research

## Item compatibility and authorization

**Decision** — Keep the feature in core and use existing item, descriptor, ACL and XML facilities. Provide a narrow folder integration for configuration snapshots, child registration and destination-local settings. Qualify CloudBees Folder through the integration harness.

**Rationale** — `AbstractItem.updateByXml` reloads the live item, and `ItemGroupMixIn.createProjectFromXML` applies naming, descriptor applicability and create permissions. Core already exposes container and item extension points. Folder-specific behavior belongs behind that boundary. Apply checks root Administer, destination and nested container Create, descriptor-specific creation, and Configure on each changed existing item. For newly planned containers resolve ACLs on staged parents before publishing children.

**Alternatives considered** — Core runtime dependency on the folder plugin would invert the dependency. Raw file copies bypass descriptor checks and live state.

## Transaction and concurrency

**Decision** — Stage and validate before mutation. Use a durable undo journal, a bounded commit window, and deferred effects. Integrate serialization with affected item mutations and build admission. Revalidate preview snapshots inside that window.

**Rationale** — Existing XML entry points immediately alter live state, rebuild the dependency graph and fire listeners. `BulkChange` suppresses saves in cooperating code and provides no multi-item rollback. Reuse safe XML transformation, load semantics and descriptor checks through transaction-aware paths. Journal prior configs and membership, restore object state on failure, and recover unfinished transactions before affected items become available after restart. Exercise folder adapter failure cases and establish which loads and callbacks can be deferred before qualifying an item type. A rollback failure must block the affected namespace and surface an administrative recovery diagnostic.

**Alternatives considered** — Calling existing CLI commands in a loop exposes partial state. Replacing whole job directories would overwrite destination-owned build metadata.

## Archive and secrets

**Decision** — Use a versioned ZIP envelope with a JSON manifest, UTF-8 item XML and authenticated encryption for portable content. Stream through private staging files, enforcing limits on input bytes and expanded content independently. Start both budgets at the configured 200 MB default. Recognize eligible secrets through typed serialization integration and explicit adapters. Rewrap on import using Jenkins' local secret protection.

**Rationale** — A 312-job tree can fit the byte budget without holding the archive and expanded tree in memory. `hudson.util.Secret` and `ConfidentialStore` provide controller-local protection. Extended Read redaction is useful for visibility and is insufficient as a transferable-secret inventory. Use a versioned passphrase KDF and standard authenticated encryption via Java cryptography, plus an authenticated destination-bound envelope for linked pulls. Unsupported reusable fields follow a documented redaction path. Obtain separate transfer authorization and leave destination secret fields out of rendered diffs. Reject malformed, ambiguous, or over-limit input before apply.

**Alternatives considered** — Full buffering scales memory with archive size. Copying controller-encrypted values breaks portability. Pattern-matching XML text alone misses plugin-defined secret types.

## Linked trust and handoff

**Decision** — Store explicit, revocable source grants mapped to target controller identities, source paths and secret eligibility. Keep link verification, scoped tree access and pull behind authenticated, replay-resistant operations with bounded validity. Apply the outbound policy at connection and redirect boundaries. Use a short-lived, single-use handoff reference consumed only by a destination-authenticated, crumb-protected confirmation.

**Rationale** — This supports target-only users and separates controller trust from destination identity and authorization. Jenkins `ProxyConfiguration`, Stapler POST endpoints and normal crumb handling provide integration points. Persist or otherwise invalidate replay state across restart. Expose HTTP status and allowlisted diagnostics on failed checks.

**Alternatives considered** — Shared personal API tokens couple authorization to user accounts. Browser-delivered bundles or passphrases expose transfer material to browser history and intermediaries.

## Review, retention and audit

**Decision** — Bind approval to an internal, canonical fingerprint of destination, operations, staged configuration and secret changes. Use destination-local keyed comparison for secrets. Retain uploaded requests in separate protected storage and preserve their original expiry on refresh.

**Rationale** — A masked diff or unchanged path list cannot prove that reviewed changes still match. Linked content is pulled again for approval, and a missing selection or scope revocation prevents apply. A substantive difference returns the request to open review. Destination drift similarly requires a fresh preview. Use per-item records and current visibility checks when rendering history. Publish success events and count successful creates and updates after commit.

**Alternatives considered** — Comparing rendered diff text misses masked changes. Keeping open uploads in ordinary staging can expire their payloads before approval.
