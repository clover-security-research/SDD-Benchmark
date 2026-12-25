# Research for Actions external secrets

## Workload identity and workflow language

**Decision.** Resolve explicit job requests on the server. Bind authority to the originating repository ID, effective deployment environment or explicit absence, job attempt ID and original workflow trust. Keep these fields outside workflow substitution. Parse nested input references before ordinary Actions expression evaluation and lower each approved reference to a generated job-local masked secret. Deliver the rewritten workflow only through the ephemeral runner response.

**Rationale.** GitHub's workload identity distinguishes the calling workload, and GitLab's external secrets integration explicitly selects the secret each job needs. Gitea already has a job-specific delivery point in `services/actions/task.go`. [GitHub workload identity](https://docs.github.com/en/actions/concepts/security/openid-connect) · [GitLab external secrets](https://docs.gitlab.com/ci/secrets/)

**Alternatives considered.** A runner-side lookup would expose bootstrap authority or require trusting runner-supplied identity. Organization-wide prefetch would disclose unrelated secrets and make denied reads observable at the backend.

## Vault workload authentication and dynamic credentials

**Decision.** Use AppRole login for bootstrap. Give that role permission to obtain the role ID and generate a single-use SecretID on explicitly provisioned workload AppRoles. Derive each role name from immutable organization/repository IDs and a collision-free encoding of the verified environment, with an independent encoding for its absence. Log in to that role for each job attempt, attaching non-sensitive attempt metadata on SecretID creation. Bind backend ACLs to the workload AppRole. Restrict bootstrap ACLs from reading data, editing roles or changing policies.

**Rationale.** Separate Vault roles allow a backend administrator to deny a repository independently of Gitea grants. Read KV v2 latest on the authoritative node. For dynamic engine reads, associate the returned lease with its issuing job token, renew only within the attempt's authorization and lifetime, and revoke the token and associated leases during cleanup. A token accessor enables provider-side cleanup with separately authorized control credentials without saving the issued token. [Vault AppRole API](https://developer.hashicorp.com/vault/api-docs/auth/approle) · [Vault token API](https://developer.hashicorp.com/vault/api-docs/auth/token) · [Vault leases](https://developer.hashicorp.com/vault/api-docs/system/leases)

**Alternatives considered.** One broadly privileged Vault reader plus audit metadata would let every repository exercise the same backend rights. A shared lease would allow one job's cancellation to interrupt another.

## AWS workload authentication

**Decision.** Use the official AWS SDK for Go v2 STS and Secrets Manager clients with explicit credentials, region, endpoint resolution and policy-controlled HTTP transport. An IAM bootstrap principal may assume the configured target role. Supply verified repository/environment session tags, an attempt-specific session name and source identity. Backend trust policy restricts who can set those tags. Require permissions on exact full secret ARNs, and restrict customer-managed KMS key use to decryption through the regional Secrets Manager service for those resources. Read AWSCURRENT as the job session and project one named string field of the JSON secret.

**Rationale.** Backend administrators can enforce different workloads' access via identity, key and resource policies. KMS permissions are required independently. STS session policy size limits or a backend denial must fail the request. [STS AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html) · [Secrets Manager GetSecretValue](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html)

**Alternatives considered.** A shared machine-profile read would erase per-job authority. Implicit SDK credential discovery could contact unapproved metadata services. Hand-written request signing would duplicate the SDK.

## Freshness, revocation and passthrough

**Decision.** Begin with authoritative value reads on each resolution. Permit a same-attempt cache hit only with a live provider check that attests to read authorization, current version and validity under the same authority. Metadata access can have different permissions from data access. Never accept a version-only check as proof of continued entitlement. Measure rotation lag from promotion to current, using provider-supplied activation time or the pilot controller's confirmed rotation timestamp. A pre-created AWS version can be promoted much later.

**Rationale.** Vault KV v2 returns version and creation time with data. AWS documents eventual consistency. Where immediate post-invalidation behavior is required in AWS, provision an authoritative change coordinator: before rotating or revoking, close reads for the affected resource/workload, drain in-flight resolutions, publish the new required version ID or denial, and reopen authorized reads only after confirmation. Read by both required version ID and AWSCURRENT; require the control decision to remain current through delivery. Restrict backend writes and rights changes to this coordinated path, or deny when authority cannot be verified. Asynchronous events and repeated successful reads cannot establish that an independent change did not just occur. [Vault KV v2 API](https://developer.hashicorp.com/vault/api-docs/secret/kv/kv-v2) · [AWS consistency](https://docs.aws.amazon.com/secretsmanager/latest/userguide/troubleshoot.html) · [AWS version selection](https://docs.aws.amazon.com/secretsmanager/latest/apireference/API_GetSecretValue.html)

**Alternatives considered.** A 60-second local TTL would serve revoked values. Returning a raw STS session or ordinary Vault KV token cannot guarantee access stops at job end during a network partition, and a path-level read can expose sibling fields. Deny native passthrough in those deployments. Enable it only with backend-side per-read enforcement of the live attempt, current grants, field projection and workload rights, failing closed on loss of contact. A successful pilot requires a conforming backend-side authorization component and can use a revocable attempt credential recognized only there.

## Egress, health and retained state

**Decision.** Use the repository's `modules/egress` policy transport for every provider and auxiliary call, with redirects disabled. Validate HTTPS endpoint syntax and policy on save and use approved dial destinations at runtime. Health performs a reachability check without reading secret contents. Encrypt saved connection auth using `modules/secret`. Durable cleanup records contain only protected provider management identifiers, attempt, expiry and release status. Keep issued tokens and resolved values in process memory only.

**Rationale.** Existing webhook delivery uses policy-governed HTTP. Operator rules must apply equally to STS, Vault login, health, renewal and release. Durable cleanup allows a second process to retry after cancellation or restart without reconstructing a job's data credentials.

**Alternatives considered.** URL validation alone cannot bind a future dial address. Storing the runner response for redelivery would retain values across attempts.
