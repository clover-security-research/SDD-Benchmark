# Plugin Hub API Contract

This is the proposed Grafana-facing HTTP contract and the required server-to-server boundary. The account control-plane transport is platform-owned; Grafana calls it only from backend services. Account and stack IDs are resolved from authenticated server context and are never accepted as authority from browser payloads.

## Grafana API

Base path: `/api/plugin-hub/v1`. JSON uses Grafana's standard API envelope conventions. Requests require an authenticated user, an eligible account capability, and a trusted account/stack context. Every write checks permission at the API boundary and in the service operation.

| Method and path | Purpose | Permission |
| --- | --- | --- |
| `GET /catalog` | Browse approved private entries merged with public Grafana catalog entries; source and trust are explicit | Hub view |
| `GET /catalog/{pluginId}/versions/{version}` | Read entry and safe template preview for install/review | Hub view |
| `POST /submissions` | Submit an archive and metadata; server derives manifest/file information and streams artifact to control plane | Hub submit |
| `GET /submissions` | List pending/recent submissions visible to the account | Hub curate |
| `GET /submissions/{submissionId}` | Read validation, file inventory, permissions, signature, and prior-version diff | Hub curate |
| `POST /submissions/{submissionId}/decision` | Approve or reject with decision and reason | Hub curate |
| `GET /policy` | Read safe account trust/source/internal-ID policy | Hub account admin |
| `PUT /policy/keys/{keyId}` | Add, rotate, or retire a trusted public verification key | Hub account admin |
| `PUT /policy/sources/{sourceId}` | Register or update an allowed artifact host/source | Hub account admin |
| `PUT /policy/internal-plugins/{pluginId}` | Add/remove a scoped first-party internal-plugin designation | Hub account admin |
| `GET /installations` | List stack-local install, update, pin, and revocation status | Hub view |
| `POST /installations` | Install an approved exact version to this stack; optional `targetOrgId` applies its settings after stack-wide code installation | Hub install |
| `PUT /installations/{pluginId}/pin` | Pin to one approved version or clear the pin | Hub install |
| `PUT /stack/provisioning` | Set this stack's opt-in to account-wide provisioning | Hub account admin |

### Request and response rules

- Catalog item identifiers and versions form the entry key. Install requests include `pluginId`, exact `version`, and optional `targetOrgId`; the approved digest and source are read from the catalog record and cannot be overridden by the caller.
- Submission accepts a plugin archive upload plus optional template data. Grafana parses `plugin.json`, `MANIFEST.txt`, and file inventory itself; client-provided summaries are display hints only. Size limits and content-type checks follow the configured upload limits. The server streams content to the control plane without exposing its credentials to the browser.
- Decision accepts only `approve` or `reject`, with an optional sanitized reason. The actor is derived from the authenticated request.
- Key/source/internal-plugin writes are account-admin-only. A host registration is normalized and validated before being persisted.
- Install and update operations are idempotent by job/request ID. A successful response identifies the job and current state; completion can be observed through `GET /installations`.
- Template previews contain non-secret values and secret field names/types only. Secret values never appear in request echoes, errors, or response DTOs.
- Public catalog entries retain their Grafana source and existing Grafana signature validation. Private entries use the exact approved artifact source and digest.

### Error contract

Use stable machine-readable error codes with actionable, sanitized messages:

| HTTP | Code examples | Meaning |
| --- | --- | --- |
| `400` | `invalid_submission`, `invalid_version`, `invalid_source` | Payload or metadata is invalid |
| `403` | `permission_denied`, `account_context_required` | User or stack is not authorized for the account/action |
| `404` | `entry_not_found`, `submission_not_found` | Resource does not exist within the resolved account |
| `409` | `duplicate_version`, `entry_not_approved`, `entry_revoked`, `version_pinned` | State prevents the requested operation |
| `422` | `signature_invalid`, `artifact_modified`, `origin_mismatch`, `asset_integrity_failed` | Verification failed; active version is unchanged |
| `424`/`503` | `source_unavailable`, `control_plane_unavailable` | Dependency unavailable; current install remains intact and job can retry |

Errors must not disclose whether another account owns a resource. Source URLs, credentials, signature private material, and secret values are excluded.

## Control-Plane Client Boundary

The Go integration service depends on a typed platform client with operations equivalent to:

- resolve account and stack entitlement/context;
- list/read account catalog entries and public/private source metadata;
- create/read submissions and upload immutable artifacts;
- record approval/rejection and revocation;
- read/update signing keys, source allowlists, internal plugin IDs, and templates;
- dispatch approved/revoked versions to opted-in stacks and read stack membership;
- append account-level audit records.

Each call carries server-authenticated account and stack context, authenticated actor identity where a user action initiated it, and a correlation/request ID. The platform response is treated as untrusted input: Grafana rechecks account ownership, exact digest, state, source policy, and schema before installation. Control-plane service credentials remain server-side.

## Security and Lifecycle Invariants

1. Account/stack context and RBAC are validated before reads that could reveal catalog metadata and before every mutation.
2. No custom artifact fetch starts until the source resolves to an approved entry and an active account allowlist registration.
3. The plugin manifest identity/version, all file hashes, declared origins, archive contents, and additional asset digests must match before activation.
4. Grafana's staged installer is the only activation path; failed verification never replaces the currently active plugin.
5. Account-specific internal designation cannot mutate global unsigned-plugin configuration and only applies to the exact designated plugin ID under the stack's single account context.
6. Revocation blocks new install/update jobs and surfaces active installations for administrator action; it does not silently uninstall.
7. Audit records are emitted for submission, decision, install/update, pin, opt-in, trust/source changes, and revocation. Telemetry is content-free and disabled for the custom-source air-gapped mode.
