# Interface contracts

## Configuration and workflow

`[actions] ENVIRONMENTS` defaults to `false`. An execution job can declare `environment: production`. Names resolve within the repository, including activated shared names in 1.29. Disabled, invalid, denied and unresolved references produce explicit job outcomes. A held attempt exposes its outstanding gates and timer deadline. Existing runner RPC carries the merged job secrets and variables on claim. Existing job token permissions are preserved.

## Repository REST API (1.28)

Base path is `/api/v1/repos/{owner}/{repo}/actions`. Use existing authentication, repository token scopes and permissions. Return paginated collections using the existing API conventions.

| Method and resource | Input and result |
|---|---|
| GET/POST `/environments` | List configurations or create from name, optional display URL and policy. POST returns 201. |
| GET/PATCH/DELETE `/environments/{environment_id}` | Retrieve, edit or remove by stable ID. PATCH accepts editable fields and expected revision for protection updates. DELETE returns 204. |
| GET `/environments/{environment_id}/secrets` or `/variables` | List secret metadata or variable names and values. |
| PUT/DELETE `/environments/{environment_id}/secrets/{name}` or `/variables/{name}` | Upsert with a value or remove. Secret mutation responses contain no value. |
| GET `/deployments/pending` | Filter by environment or run. Returns attempt identity, target, ref/SHA, workflow source, hold reasons and deadline, plus evidence link and review fingerprint when available. |
| POST `/deployments/{attempt_id}/review` | Submit decision `approve` or `reject` with the review fingerprint. Returns resulting state and quorum progress. |

Configuration requires repository administration. Pending reads require repository Actions read access. Reviews require current eligibility and a user principal, including user-authenticated integrations. Use 403 for denied operations and disabled feature access, 404 for absent or inaccessible resources per existing route conventions, 422 for invalid configuration and 409 for stale revision/evidence or closed attempts. Identical decision redelivery has no second effect.

## Web UI and audit

Settings → Environments provides administration and a pending deployment list. Reviewers with access can select explicit attempts for batch approval. Each selection includes its review fingerprint and returns its own outcome. The run page shows the pinned workflow and comparison, candidate commit changes when no baseline exists, the outstanding gates and available review/retry actions. Use existing CSRF-protected mutations. An unreadable evidence view blocks approval with an explanation. Audit readers can filter and export `actions:environment` and verify retained records against independent checkpoints.

## 1.29 additions

Organization settings activate and manage shared targets, with collision details returned to authorized administrators. Add paginated GET `/deployments` for authorized integration history with result and decision provenance. POST `/deployments/{attempt_id}/override` requires an instance administrator and a nonblank reason, and can skip only outstanding wait, human and external gates. External delivery sends delivery ID, run ID, attempt ID, environment, repository, commit and actor. POST `/deployments/{attempt_id}/external-decision` accepts delivery ID and approve/reject from the configured integration principal with an authenticated attempt-bound credential. The server checks the current pending gate before consuming the credential. Disabled or disallowed destinations and delivery failures leave the gate unsatisfied.
