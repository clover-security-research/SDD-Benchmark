# Promotion data model

| Entity | Fields and relationships | Validation and lifetime |
|---|---|---|
| Controller identity | Version, public key, fingerprint, private key handle | Controller-local confidential key storage. Identity change invalidates pinned trust. |
| Controller link | Destination folder identity, display name, source URL and verified fingerprint, status, last safe test result | Unique name per folder. Pending until both identities are verified and the source grant is active. Configuration and retest require folder Configure. |
| Source grant | Destination fingerprint, allowed source item roots, embedded-secret disclosure flag, enabled state | Source administrator owns grant. Apply scope to every descendant returned by browse or pull. Revocation takes effect on new peer requests. |
| Bundle | Manifest version, source URL/fingerprint, exporter, timestamp, referenced plugin versions, ordered items with relative path/type/configuration and protected secret material | Selected item uses empty relative path. Require unique canonical paths and explicit included ancestors. Reject invalid names, unsafe archive names, duplicate entries, unsupported versions/types and excessive expanded size. No build state or credential-store content. |
| Preview | Opaque ID, target folder and root item name, actor, provenance, staged content reference, item actions, masked diff and warnings, effective content signature, target baselines, creation/expiry | Bound to target actor and destination. Baseline includes item existence, type, effective configuration and protection context. Secret changes expose a marker only. Retire on successful apply or expiry. |
| Promotion request | ID, generation, requester, governing folder, destination, source selection or immutable upload, reviewed preview and signature, approver, timestamps, status, failure reason | Read and mutate under current local authorization. Pending uploads survive ordinary staging cleanup. Remove protected material at closure. |
| Apply attempt | ID, request/generation when applicable, destination scope, preimages, planned creations, commit state, history/event intents | Durable recovery record outside item trees. Restrict preimage access and remove after successful checkpoint or completed rollback. |
| History entry | Attempt ID and item identity, importer, optional approver, provenance, filtered manifest, masked diff, timestamp | One per committed create/update. Display requires Item/Read and filters other item metadata by visibility. |
| Settings | Bundle limit, ordinary staging lifetime, approval deadline | Administrator-managed, positive values. Defaults 200 MB, 24 hours and seven days. |

## Request transitions

- Open on Apply into a protected destination. Refreshing an open linked request replaces its reviewed generation on the same request.
- Open → Approved when a distinct eligible approver authorizes the current generation before expiry. Re-pull linked content and compare the reviewed item set and effective content. A change installs a fresh preview in Open and requires another approval. A stale destination baseline also returns to review.
- Approved → Applying under a single atomic claim, with requester permissions and governing-folder approval eligibility rechecked. Applying → Applied after commit, or Failed after rollback. Failed and Applied are terminal.
- Open → Expired at the configured deadline. Expiry and approval must claim the same state atomically. Recovery reconciles interrupted Applying attempts against their durable commit marker before admitting another attempt.
