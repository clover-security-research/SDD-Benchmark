# Research Decisions

## Delegation and authentication

**Decision** — Use a dedicated realm compliance membership relation and owner-only management routes. Operators must be active members. Authenticate ordinary callers through existing Zulip request handling and recognize dedicated opaque tokens only on compliance export routes. Store token digests and public IDs and recheck issuer membership at each use.

**Rationale** — Generic group settings and exports have visibility and permission semantics different from confidential case operations. The ordinary export endpoint is implemented in `zerver/views/realm_export.py` and the API permission patterns live in `zerver/decorator.py` and `api_docs/roles-and-permissions.md`.

**Alternatives considered** — Administrator privileges and normal API keys would extend discovery or credential scope beyond the requested delegation. A visible general-purpose group would expose membership through unrelated surfaces.

## Holds and destructive operations

**Decision** — Keep compliance evidence and hold references separate from archive transactions. Capture already recoverable evidence at activation through an atomic hold boundary and preserve later evidence before destructive changes. Retain metadata needed for interpretation before anonymization, channel or recipient changes and linked object removal. Keep immutable copies or enforce pins for referenced assets before their source can disappear.

**Rationale** — `zerver/lib/retention.py` moves rows in batches and purges by archive transaction. Transactions can contain several senders. `zerver/actions/users.py` can anonymize a profile and remove related rows. `zerver/actions/uploads.py` handles independent reference changes and orphan cleanup.

**Alternatives considered** — Skipping deletion changes member-visible behavior. Keeping full archive transactions extends retention to unrelated records and still leaves mutable or cascading dependencies.

## Snapshot and import

**Decision** — Use a compliance-specific projection with the logical export record format and a versioned manifest. Snapshot reads use a single repeatable-read view. Register snapshot protection before opening that view and defer GC of source versions reachable by the collection until its staged attachment inventory is pinned and checked. Use the existing import entry point with a compliance mode selected by the manifest.

**Rationale** — `zerver/lib/export.py` provides record serialization and sharding, and `zerver/lib/import_realm.py` remaps identities. The full-organization exporter sweeps a wider closure and may include unrelated configuration. The existing selective CLI serves a different output format. [Zulip export and import documentation](https://github.com/zulip/zulip/blob/main/docs/production/export-and-import.md)

**Alternatives considered** — Independent batch transactions allow scope drift. Ordinary realm export post-filtering risks both incomplete dependencies and unrelated records. JSON/CSV search output lacks a clean Zulip import path.

## Private storage and grants

**Decision** — Use encrypted, service-private objects for staged evidence and bundles. Use deployment-configured S3 encryption plus private access or encrypted local storage with managed keys. Stream through an authenticated one-time grant handler with a five-minute default. Check audience, membership or destination revision, expiry, feature gate and bundle state at redemption.

**Rationale** — Ordinary `RealmExport.export_path` and direct S3 presigned URLs cannot provide immediate authorization checks against current membership and job state. Grants and object keys are scoped to the realm and bundle revision. Audit successful authorized stream starts. Track cleanup retries independently.

**Alternatives considered** — Public paths and direct signed storage URLs retain authority until their storage expiry. This fails immediate logical revocation after job deletion.

## Delivery and recurrence

**Decision** — Require operator registration and deployment approval of the exact destination revision and network route. Use HTTPS for both methods, bounded connection and transfer budgets, no redirects, DNS/IP enforcement at actual connect, and destination-specific fetch authentication. Allow explicitly approved private routes for self-hosted S3. Store encrypted credentials with deployment-managed keys. Require a verified checksum acknowledgment for callback success so early removal cannot invalidate an unfetched notice. Use stable logical delivery IDs, fixed S3 keys, verified checksums, and callback idempotency keys across retries.

**Rationale** — boto3 supports region and endpoint settings. Route authorization has to cover the actual peer and survive retries. Persist interval windows and advance a schedule cursor transactionally after success. Backoff and dead-letter status live in database state, so worker restart or queue redelivery cannot skip a collection window.

**Alternatives considered** — Public-IP-only rules exclude legitimate on-premises destinations. Trusting operator input or DNS at registration alone fails route confinement. Advancing on dispatch or generation loses failed intervals.

## Audit and disable behavior

**Decision** — Use a dedicated realm-scoped append-only audit table with immutable actor labels and stable reference snapshots, plus paginated export under the operator gate. Consequential actions and their audit entries commit together where possible. Record system, initiating user, token and schedule references as applicable. Existing RealmAuditLog actor and subject relations can cascade on deletion. Feature disable denies use and stops new generation and delivery. Existing hold protections and expiry cleanup continue until an authorized release after re-enable.

**Rationale** — The organization audit trail should outlive job rows, deleted accounts and destination rotation. Disabling access should not silently release evidence obligations.

**Alternatives considered** — Worker logs lack durable attribution and deletion independence. Treating disable as release could permanently destroy held evidence.

## Product defaults selected for planning

Use REST-first management, UTC weekly schedules with explicitly configured first window, five-minute one-use grants, 30-day default hosted retention, and at most eight delivery attempts within a 24-hour retry window. A terminally failed schedule remains on the same interval until an operator retries it. These choices resolve implementation defaults for this design. The specification controls feature scope, release sequence and success criteria.
