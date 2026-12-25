# Provider adapter contract

Each operation receives a deadline and a validated connection revision. Data operations also receive server-derived repository, verified environment (including absence), task ID and canonical resource/field. Providers return classified outcomes: denied, unavailable, invalid reference, stale version or unsupported capability. Provider response bodies never cross the adapter error boundary.

| Operation | Successful result | Required evidence |
| --- | --- | --- |
| Probe | Time and reachability classification | TLS connection to the configured service through the instance egress policy. An authenticated read is unnecessary. |
| Resolve latest | Selected string, authoritative version/activation time where available, expiry and cleanup locator for leased reads | A current provider decision under the verified workload identity. Discard sibling fields immediately. |
| Validate reuse | Allow for exact cached version until this delivery, or force a read | Proof of current data-read permission and current version/lease. Failure to obtain proof forces authoritative resolution or denial. |
| Renew or release | New deadline, confirmed closure or retryable failure | Operation bound to the same issuing attempt and generation. Never renew a terminal or unauthorized attempt. |
| Issue direct credential | Ephemeral credential, audience, expiry and non-bearer cleanup locator | Backend limits each use to the requested tuple, current workload rights and live job lifetime. Reject unsupported deployments before minting. |

## Authoritative reads for eventually consistent deployments

A cooperating change controller is an operator prerequisite when the provider cannot prove the current decision. Configure a trusted controller binding in the connection. All rotation, promotion, policy and revocation writers for affected resources must participate. Require an authenticated, policy-checked exchange with these semantics:

1. Acquire a short-lived read permit for the workload, resource and attempt. The controller returns a decision generation, exact current version and activation time, or denies the read. A version ID supplied by workflow YAML is invalid.
2. Read that exact current version under the workload identity. Validate the permit through the delivery decision, then release it. If the permit expires or the controller cannot confirm authority, discard the value. With AWS request both the expected VersionId and AWSCURRENT.
3. A writer closes the affected scope to new permits, drains or expires all outstanding permits, applies the provider change and commits the confirmed version or denial before reopening. KMS and IAM entitlement changes must participate too. Publish explicit denial while backend permission changes converge.

Treat an uncoordinated AWS account as unsupported for strict delivery. The pilot must qualify the controller with a real rotation and revocation before claiming AWS acceptance.

## Direct access

Qualify an operator-provided backend authorization endpoint that accepts a job-bound credential. On every read it checks the authoritative active attempt and grant revision with Gitea, enforces its own workload policy, projects the single field and fails closed on disconnect. Bind the credential's audience so that native provider endpoints reject it. Protect this introspection channel using service authentication independent of the job credential. Return only active/inactive and the exact authorized tuple. Serialize terminal-state publication and authorization decisions so requests starting after termination cannot pass. A native STS session or ordinary Vault path token alone cannot satisfy this contract. Qualify direct access separately from server-mediated field delivery.
