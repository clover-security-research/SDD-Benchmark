# Handover: Security Review and PRD Departures

Input for task T087. People must complete both parts before the feature is enabled for pilot organizations.

## Security review

| Invariant (see [plan.md](plan.md#security-invariants)) | Code | Tests |
|---|---|---|
| 1. Untrusted, refused or malformed references cause no backend request | `services/actions/secrets_trust.go`, `services/secretbackend/resolve.go` | `TestActionsExternalSecretUntrusted`, `TestActionsExternalSecret/NotGranted` |
| 2. The approved path is the path sent | `modules/secretbackend/path.go`, `vault.go` | `TestValidatePath`, `TestVaultRead`, `TestPolicy` |
| 3. The stored credential never reads a secret | `modules/secretbackend/vault.go`, `aws.go` | `TestVaultAppRole`, `TestActionsExternalSecretAWS/AccessKey`, `TestActionsExternalSecretIdentity/AppRole` |
| 4. An identity that is too broad is revoked | `modules/secretbackend/vault_acl.go` | `TestVaultACL`, `TestVaultVerify`, `TestActionsExternalSecretIdentity` |
| 5. Separate issuer and key for resolution | `services/secretbackend/identity.go` | `TestActionsExternalSecretIdentity/JobTokenIsNoIdentity` |
| 6. Egress policy at dial time, no redirects | `modules/secretbackend/httpclient.go` | `TestHTTPClient`, `TestValidateEndpoint` |
| 7. AWS uses only the connection's credentials | `modules/secretbackend/aws.go` | `TestAWSClient` |
| 8. Backend errors reach users only as categories | `modules/secretbackend/backend.go` | `TestVaultRead`, `TestActionsExternalSecretNoLeak` |
| 9. A lost passthrough token lives at most 5 minutes | `modules/secretbackend/vault.go` | `TestVaultPassthrough`, `TestActionsExternalSecretPassthrough` |

Points that deserve attention:

- `services/actions/secrets_trust.go`: trust is recorded when a run is created and checked again when a job starts.
- `modules/secretbackend/vault_acl.go` interprets Vault's `resultant-acl`, which HashiCorp documents as internal. Anything it does not understand is refused.
- Lease handles contain a Vault token. They are encrypted with `SECRET_KEY` and erased when the lease ends.

## Verified with real backends

A temporary test ran the scenarios through Gitea with a mock runner. `$` marks what was checked only with the fake servers of the integration tests.

| Quickstart scenario | Vault 1.15.6 | Vault 1.20.4 | OpenBao 2.7.4 |
|---|---|---|---|
| 1 Resolve, and connection test | yes | yes | yes |
| 2–4 Refusals without a request | $ | $ | $ |
| 5, 6 Rotation and removal | yes | yes | yes |
| 7 Outage | $ | $ | $ |
| 8 Refused by the backend | yes | yes | yes |
| 9 Attribution | token metadata was verified, the audit log was not read | same | same |
| 10 Environment | connection test only, branches and tags $ | same | same |
| 11 PostgreSQL credentials with a 4 second lease: renewed, then released | yes, without a restart or a cancelled run ($) | same | same |
| 13 Passthrough | yes | yes | yes |
| 12, 14, 15 | $ | $ | $ |
| AppRole | yes | yes | yes |
| Namespace | not available in the community edition | same | yes |

SC-007: fetching a job with 10 references took 90–155 ms in total with local backends (5 samples for each backend).

## Still open

- Repeat scenarios 1, 2, 5, 8 and 9 with a real AWS account. Only a fake AWS server was used so far.
- Test Vault Enterprise namespaces, and other Vault versions that shall be supported.
- Run the quickstart with a real runner and read the backend's audit log (scenario 9).
- Submit the [documentation draft](documentation.md) to the documentation repository.

## PRD departures to confirm

Product, Actions and Security must confirm the table [Decisions that depart from the PRD](spec.md#decisions-that-depart-from-the-prd). The implementation follows all of its rows.

| Decision | Confirmed by | Date |
|---|---|---|
| No cache across jobs | | |
| Per-job identity | | |
| Grants must list paths | | |
| Environments tied to protected refs | | |
| Passthrough is opt-in per grant | | |
| Stricter than stored secrets for untrusted runs | | |
| Network policy on every call | | |
| No version pinning in 1.29 | | |
| AWS Secrets Manager only as cloud backend | | |
| Leases are renewed, values are not replaced | | |
| References visible to users with write access only | | |
