# Plugin Hub Interfaces

The proposed API namespace is `/api/plugin-hub`. The server resolves the account from authenticated context and checks stack ownership on stack routes. Catalog cursors are scoped to their account and filters. Release selections use opaque IDs carrying provenance.

| Method and route | Authorization | Behavior |
|---|---|---|
| GET `/catalog` | Account member | Paginated public and private releases with plugin ID, version, source, status, approver when applicable and current selection eligibility. |
| GET `/releases/{release}` | Account member with visibility for release state | Release details and nonsecret template preview with credential presence. Pending releases are visible to their submitter and authorized curators. |
| POST `/signatures` | Submit permission | Sign the canonical release descriptor with the account's active signer. Return signature and key ID. |
| POST `/releases` | Submit permission | Accept a signed release descriptor, registered artifact reference and optional template with write-only credentials. Return 201 on creation and 200 on an identical replay. |
| GET `/releases/{release}/review` | Curate permission | Return manifest summary, verified inventory, permissions and approved baseline diff or first-release indicator. |
| POST `/releases/{release}/approve` and `/revoke` | Curate permission | Change release state and record actor. Approval durably schedules fan-out. Duplicate requests are idempotent. |
| GET and PUT `/policy/sources/{source}` | Account admin | Read and manage registered sources. Protected values are accepted only on write. |
| GET `/policy/keys`, POST `/policy/keys/rotate`, POST `/policy/keys/{key}/withdraw` | Account admin | Read key metadata, rotate the active signer and withdraw verification trust. |
| PUT `/policy/first-party/{plugin}` | Account admin | Set or clear first-party designation. |
| GET and PUT `/stacks/{stack}/preferences` | Stack install permission | Read and replace automatic provisioning preference. |
| GET `/stacks/{stack}/installations`, PUT `/stacks/{stack}/installations/{plugin}` | Stack install permission | Read status or set explicit desired release. Writes acknowledge durable work with HTTP 202 and operation ID. |
| PUT and DELETE `/stacks/{stack}/installations/{plugin}/pin` | Stack install permission | Set or clear pin with expected installation revision. |
| GET `/stacks/{stack}/operations/{operation}` | Stack install permission | Return pending, progress or terminal status with safe error code and current active release. |

Use Grafana's standard REST errors. Return 403 for insufficient permission or disabled entitlement, 404 for hidden or foreign resources, 409 for changed duplicate versions or revision conflicts, and 422 for invalid or ineligible release inputs. Error bodies and logs exclude secret values. Retryable stack writes accept an account/stack-scoped idempotency key. Reuse of a key with different inputs returns 409.

The catalog displays provenance and version before installation. The review view exposes verified contents and baseline changes. The stack view shows active release, pending operations, pin and provisioning preference. Template controls expose nonsecret defaults and credential presence only. Trust controls expose current signer, retained keys and withdrawal status.
