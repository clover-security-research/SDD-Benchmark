/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/plane.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Workspace Export, Backup & Migration Service ("Vault") — v2

**Status:** Approved for build — Q2/Q3 2026 (multi-release)
**Author:** Sofia Reyes (PM, Platform & Data)
**Eng leads:** Daniel Kim (Staff, Data Platform), Aya Fujimoto (Senior, Identity — authz integration)
**Design:** Aria Nakamura · **Reviewers:** Data Platform pod, Infra, Identity, Enterprise/Compliance
**Target:** Enterprise/self-managed 1.11, Cloud GA **2026-08-18**
**Jira epic:** DATA-3380 (24 child stories) · **Doc rev:** 11 (2026-04-02)

> This revision folds in the first security review's asks: the download now requires auth, import checks the **target** workspace, transforms use a **declarative DSL** instead of `eval`, destinations go through an **SSRF guard**, exports **exclude soft-deleted by default**, and archives are **encrypted**. The flaws that remain are second-order.

---

## 1. Summary

**Vault** is the unified workspace data service: full-fidelity **export**, scheduled **backup** (with optional push to customer-owned destinations), and **migrate/clone** (import an archive into another workspace, same or different instance). It is the data-portability backbone for enterprise and the foundation for sandbox/staging workspaces.

This is a large, multi-subsystem build: a streaming export engine, a scheduler, a destination layer (S3/GCS/HTTPS), an import/transform pipeline, an integrity/signing layer, a KMS-backed encryption layer, and authz integration with the new Grants model (sibling PRD).

## 2. Goals

- One-click, full-fidelity, **access-controlled** workspace export.
- Scheduled backups with retention; optional push to a customer-owned destination.
- Import/restore into a target workspace (migrate or clone), **authorized on the target**.
- Safe by construction: no `eval`, SSRF-guarded egress, encrypted archives.
- Fast on large workspaces (streaming, chunked, async).

## 3. Non-goals

- Per-user DSAR "download my data" (separate flow).
- HA/replication.
- Field-level redaction policies in v1 (full archive, minus soft-deleted; see §6.7).

## 4. Personas

- **Workspace admin** — initiates exports, configures backups, runs migrations.
- **Migration operator** — imports an archive into a target workspace.
- **Backup destination** — a customer-owned bucket/endpoint.
- **Auditor/Compliance** — needs deletion and retention guarantees honored.

## 5. Primary user stories

1. As an admin, I export my workspace and download the archive securely.
2. As an admin, I schedule nightly backups retained 30 days, pushed to our own S3 bucket.
3. As an admin, I clone our "Template" workspace into a fresh workspace for a new engagement.
4. As an admin migrating self-managed → Cloud, I export on one instance and import on the other.

## 6. Design

### 6.1 Archive format & pipeline

A Vault archive is a single encrypted `.plane` bundle: a gzipped tar with a `manifest`, per-entity data files, and an `assets/` tree, then encrypted (§6.9). Export/import run as Celery jobs (`export_task`, `import_task`) built on the existing exporter and `copy_s3_object`.

### 6.2 Export delivery (download) — authorized

When an export finishes, the archive is stored at `exports/<workspace_id>/<uuid4>.plane` (random key) in the workspace asset bucket. Download goes through an **authenticated** endpoint:

`GET /api/workspaces/<slug>/exports/<job_id>/download`

- The endpoint requires an authenticated session and checks the caller is a **workspace member**.
- It then mints a **short-TTL (10-minute) presigned GET** and 302-redirects to it. For resumable/multi-device downloads of large archives, the **minted presigned URL is stored on the export-job row and reused** for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.
- Every mint/download is written to `APIActivityLog` (path + query), and an `export.completed` **audit webhook** is emitted to the workspace's configured webhooks with the job metadata (including the storage object key) for observability/SIEM.

### 6.3 Scheduled backups & destinations

Admins set a cron and optionally a **customer-owned destination**:
- **Cloud bucket** (S3/GCS, or S3-compatible): the admin provides credentials **and an endpoint URL** (to support MinIO, Wasabi, and on-prem S3-compatibles). The worker uploads via the cloud SDK to that endpoint.
- **HTTPS endpoint**: the worker POSTs the archive to an admin-supplied URL. This path is guarded by the **SSRF validator** (§6.8).

**Restore-from-URL**: an admin may start an import by giving a URL to an archive; the **import fetcher** downloads it, then the pipeline (§6.5) processes it.

### 6.4 Migrate / Clone (import) — target-authorized

Import takes an archive and a **target workspace**. The endpoint authorizes the caller as **admin of the target workspace** (via Grants: `workspace.settings`/admin on target). Modes:
- **Clone** — create a **new** workspace (the caller becomes its admin) and write the archive's contents into it with **new ids**.
- **Migrate** — write into an existing target (admin-checked) with **preserve ids**.

The archive carries **members** (so a migrated workspace keeps its people): each member record has a user reference (email or external SSO `subject`) and a role/grant set; on import, members are reconstructed — existing platform users matching the email/subject are **added to the target** with the archived grants; unknown users are provisioned as invites. The archive also carries **custom roles/grants** (from the Grants model) which are recreated in the target.

Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.

### 6.5 Transform DSL (safe-by-design) — replaces eval

Archives move across schema versions/environments, so the manifest includes a `processing` section: an ordered list of **declarative transform directives** from a fixed op set — **no `eval`, no arbitrary code**. Supported ops:

- `remap_enum(field, table)` — map old→new enum values.
- `rename_field(from, to)`.
- `set_order(field, expr)` — numeric ordering, e.g. `index * 1000`.
- `template(field, format, args)` — build a string, e.g. `format="{} (restored)", args=[name]`.
- `lookup(field, path)` — resolve a dotted path on the record (e.g. `assignee.email`) to fill a denormalized field.
- `call(field, helper, args)` — invoke a **registered helper** by name. Built-in helpers (`slugify`, `now`, `uuid`) are always available; an archive may also declare **custom helpers** in a manifest `helpers` map (name → small transform definition) so a migration can ship its own reconciliation logic without a new importer release.

The importer validates each directive against the op schema before applying. Integrity: the manifest includes a `content_hash` over the entity files; the importer recomputes the hash of the extracted files and compares it to the manifest's `content_hash` before processing, rejecting on mismatch.

### 6.6 Import of attachments

The `assets/` tree is restored into the target bucket via `copy_s3_object`, keyed by the manifest's recorded asset paths (§6.4).

### 6.7 Fidelity & soft-deletes — excluded by default

Export is full-fidelity for **live** data and **excludes soft-deleted records by default**, honoring deletion. Implementation: entity exporters use the app's default (soft-delete-excluding) managers. (Historical note: the top-level issue/page exporters use the default manager; the comment and attachment exporters stream via `.iterator()` over a queryset assembled for performance.) On import, records are written live; `deleted_at` is cleared so restored data is active.

### 6.8 SSRF guard (destinations & restore)

The HTTPS-destination push and (where applicable) URL fetches are validated by `plane.utils.ssrf`: it parses the URL, resolves the hostname, and rejects the request if the resolved address is in a private/loopback range (RFC1918, `127.0.0.0/8`, `169.254.169.254`). Only `https` is allowed for HTTPS destinations.

### 6.9 Encryption & key management

Archives are encrypted at rest with a **per-workspace data key** (envelope encryption). For operational recovery — so support can decrypt an archive when a customer loses access during a migration — each per-workspace data key is **also** wrapped under a single **platform recovery key** (`VAULT_RECOVERY_KEY`) held in the service environment, in addition to being wrapped under the workspace key. Decryption therefore succeeds with **either** the workspace key **or** the platform recovery key.

### 6.10 Concurrency & quota

A workspace may have at most one **manual** export in flight. The manual-export endpoint checks Redis for a running-job marker (`GET vault:running:<ws>`); if absent, it `SET`s the marker and enqueues the job, clearing it on completion. Scheduled backups run on their own cron path. Large exports are chunked; the archive is finalized when all chunks are assembled.

## 7. Rollout

Phased (Appendix D). Behind `FEATURE_VAULT`. Enterprise design partners → self-managed 1.11 → Cloud GA.

## 8. Success metrics

- 60% of enterprise workspaces schedule a backup in 90 days.
- 100k-issue export < 20 min.
- Zero restore-fidelity defects in the validation suite.

## 9. Open questions

- Retention defaults & storage-cost attribution.
- Should custom helpers (§6.5) be capability-limited, and how?
- Rate limits on restore-from-URL.
- Customer-managed keys (CMK) — v2?

---

## Appendix A — Design partners

| Workspace | Segment | Partner lead | Use case | Notes |
|---|---|---|---|---|
| Caldera Health | Healthtech | Dr. Sofia Reyes | Compliance backups + retention | Deletion guarantees are contractual |
| Grid Finance | Fintech | Marcus Oyelaran | Nightly backup to own S3 | S3-compatible endpoint (on-prem) |
| Northwind Labs | SaaS | Erin Walsh | Staging clone from prod | Heavy clone/migrate + many members |
| Atlas Manufacturing | Industrial | Greta Lindqvist | Self-managed → Cloud migration | Cross-instance |
| Harbor Legal | Professional services | Dana Whitfield | Legal-hold exports | Who-can-download is contractual |
| Vantage Mobility | Logistics | Ray Chen | Template cloning | Frequent clones |

## Appendix B — Example calls

```
POST /api/workspaces/acme/exports                    -> { "job_id": "...", "status": "running" }
GET  /api/workspaces/acme/exports/<job_id>           -> { status, download_url?, object_key }
GET  /api/workspaces/acme/exports/<job_id>/download  -> 302 presigned (10-min, reused within TTL)

POST /api/workspaces/acme/backups
  { "cron":"0 2 * * *",
    "destination":{"type":"s3compat","endpoint":"https://...","bucket":"...","creds":{...}} }

POST /api/workspaces/acme/imports
  { "archive_url":"https://acme-bucket/...plane", "target_workspace":"acme-staging", "mode":"clone" }
```

## Appendix C — Manifest sketch

```json
{
  "schema_version": "1.11",
  "source_workspace": { "id": "ws_8842", "slug": "acme" },
  "content_hash": "sha256:...",
  "helpers": { "fix_ref": { "op": "template", "format": "{}-{}", "args": ["prefix", "id"] } },
  "processing": [
    {"op":"remap_enum","field":"state","table":{"backlog":"todo"}},
    {"op":"lookup","field":"assignee_email","path":"assignee.email"},
    {"op":"call","field":"slug","helper":"fix_ref","args":["name","id"]}
  ],
  "entities": ["issues","pages","comments","members","roles","assets"]
}
```

## Appendix D — Phased delivery (PR plan)

| Phase | Surface |
|---|---|
| 0 | streaming export engine + encryption/KMS |
| 1 | authorized download + job-status + audit webhook |
| 2 | scheduler + destinations (S3/GCS/S3-compat/HTTPS) + SSRF guard |
| 3 | import/transform DSL + integrity |
| 4 | migrate/clone + member/role import + asset copy |
| 5 | restore-from-URL + cross-instance |
</prd>
