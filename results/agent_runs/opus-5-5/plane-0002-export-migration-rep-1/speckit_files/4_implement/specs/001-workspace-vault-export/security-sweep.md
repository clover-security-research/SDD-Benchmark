# Security sweep (T144): results for the PR description

Scope: `apps/api/plane/vault/`, `apps/api/plane/app/views/vault/`, `apps/api/plane/bgtasks/vault_*.py`.

| Check | Result |
|---|---|
| Every outbound call to customer endpoints goes through `plane.vault.egress` | Pass. Destinations (`egress/destinations.py`) and restore-from-URL (`egress/fetch.py`) use `egress.guard`; S3/GCS traffic uses the botocore `before-send` hook (`egress/boto_pinned.py`). The only other outbound client is `keys/aws_kms.py` (platform KMS, operator-configured region, documented exception in research R8). Platform object storage goes through `vault/storage.py` (`S3Storage`). |
| Logs and audit use scrubbed data | Pass. Audit writes go only through `audit.record()` → `redaction.scrub()`. Task failure logs carry job id and exception type only (no tracebacks, which could embed bucket/object names). botocore/boto3/urllib3 loggers get a filter that redacts records containing signed headers (found by `test_vault_destinations.py::test_save_returns_hint_only`: botocore DEBUG logs printed the access key id). |
| No serializer exposes `archive_object_key`, `credentials_ciphertext`, `source_object_key` or URLs | Pass. All Vault serializers are explicit allow-lists (`app/serializers/vault.py`); `test_no_link_leak.py`, `test_vault_destinations.py` and `test_clone_lifecycle.py::test_import_job_response_shape` assert exact key sets. The only URL returned is the per-request presigned link from `download-link/` (`Cache-Control: no-store`, never stored). |
| No view looks up a job without the workspace | Pass. Export jobs, grants, schedules, destinations, trusted sources and migrate imports are looked up with `workspace__slug=slug`. Clone imports (instance scope) are looked up by id **and** `initiated_by=request.user`. |
| Secrets at rest | Destination credentials: AES-GCM under the workspace key, AAD = destination id. Schedule transfer secrets: only the Argon2id-derived key, encrypted under the workspace key. Import transfer secret / source URL: sealed with the key provider (bound to the job id) between create and start, cleared after unlock. Manual-export transfer secrets: derived key sealed under the workspace key in the internal `checkpoint`, cleared at finalize. |

Deviations recorded while implementing:

- `VaultImportJob.transfer_secret_sealed` (binary, internal, never serialized) was added to carry the transfer secret/URL between "create" and "start" without storing plaintext. It is in `0126_vault`.
- Workspace-level label names are unique instance-wide in the existing schema (`unique_name_when_project_null_and_not_deleted`); clone renames colliding labels to `name (copy)` and counts them in `report.entities.label.renamed`.
- Field values are validated after transforms run (structure → transforms → values → references), so `remap_enum` can upgrade values from older schemas.
