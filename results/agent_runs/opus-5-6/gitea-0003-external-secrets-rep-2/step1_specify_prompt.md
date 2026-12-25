/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/gitea.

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
# PRD: External Secret Backends & Rotation for Actions

| | |
|---|---|
| **Status** | Draft v0.5, in review |
| **Author** | Mara Lindqvist (Product) |
| **Engineering lead** | Tomasz Okafor (Actions) |
| **Design** | Priya Venkataraman |
| **Contributors** | Wen-Li Hsu (Secrets), Jonas Reiter (Runners), Dilan Abeywardena (Security review scheduled Q1) |
| **Last updated** | 21 November 2026 |
| **Target release** | 1.29 (feature freeze 5 February 2027) |
| **Tracking** | #28190 (external secrets for Actions), #22142 (secrets storage) |

## 1. Summary

Today, Actions secrets live only in Gitea's own encrypted store, copied in from wherever they really come from (Vault, AWS/GCP KMS, Azure Key Vault). This PRD lets a workflow **reference a secret in an external backend** directly: an org connects a backend once, workflows reference secrets by path, and Gitea resolves them at job time with short-lived leases and honors rotation — so the source of truth stays in the backend and secrets aren't duplicated into Gitea.

## 2. Background and problem

Enterprises keep secrets in a dedicated manager with policy, rotation, and audit. Mirroring them into Gitea's secret store duplicates them, breaks rotation, and spreads the blast radius. Teams want Gitea Actions to pull from the backend on demand, with leases and rotation, and never persist the values.

What we heard across 11 organizations (September–November 2026):

- "Our secrets live in Vault with rotation. Copying them into Gitea defeats the point." (platform lead, Aether Payments)
- "We need short-lived, leased credentials in CI, not static secrets." (SRE, Halvorsen Robotics)
- "A rotated or revoked secret must stop working in CI immediately." (security eng, Beacon Health Co-op)

## 3. Goals

- **G1. Reference external secrets** from workflows without copying them into Gitea.
- **G2. Least-scope reads.** A job reads only the secrets its repository/environment is granted, identified by path; it can never read a path it wasn't granted.
- **G3. Isolation.** One repository's resolved secrets never reach another repository or job.
- **G4. Honor rotation and revocation.** A rotated or revoked secret is never served from any cache or lease after it is invalidated.
- **G5. Faithful identity.** The backend's own access policy and audit can attribute a read to the acting repository/environment; Gitea does not collapse all reads into one principal that erases backend-side authorization.
- **G6. No credential leakage to untrusted triggers.** External contributors (fork PRs) never obtain production secrets or backend credentials.
- **G7. Safe outbound.** Backend calls respect the instance network policy.

## 4. Non-goals

- Being a secret manager (Gitea remains a consumer).
- Replacing Gitea's own secret store (kept for orgs without a backend).
- Non-Actions consumers of external secrets.

## 5. Personas

- **Sofia, org owner.** Connects backends, sets which repos/envs may use them.
- **Ravi, repo maintainer.** References secrets in his workflows.
- **Dana, platform/secops.** Owns the backend and its policies.
- **Eli, external contributor.** Opens fork PRs.
- **Mina, security reviewer.** Checks that references can't reach secrets a repo wasn't granted, cross jobs, survive rotation, or leak to forks.

## 6. Functional requirements

### 6.1 Backend connections

An org owner creates a **connection** under **Org → Actions → Secret backends**:

- A **type** (HashiCorp Vault, AWS KMS/Secrets Manager, Azure Key Vault, GCP Secret Manager), a **backend URL/endpoint**, and a Gitea-held **auth method** (Vault AppRole, a cloud IAM role, a service-account key) by which Gitea authenticates to the backend. The URL is validated when saved.
- A **health check** periodically calls the backend's status endpoint and records reachability.
- The connection's backend credential is stored encrypted with `SECRET_KEY`.

### 6.2 Referencing secrets in a workflow

A workflow references an external secret instead of a stored one:

```yaml
env:
  DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password') }}
```

- A reference names a **connection**, a **path** in the backend, and a **key**. The path may include workflow context and inputs, so one reusable workflow can resolve the right secret per service/environment without a separate reference each.
- References are resolved at job start (6.3).

### 6.3 Resolution and injection

- When a job starts, Gitea resolves each reference by authenticating to the named connection's backend with the connection's auth method (6.1) and reading the path/key. Values are injected into the job as masked secrets.
- Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.
- A reference is allowed only if the job's repository/environment may use the named connection (6.6).

### 6.4 Leases and caching

- For backends that issue leased/dynamic credentials, Gitea requests a lease at resolution and renews it for the job's duration; on job completion the lease is released.
- To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key. A cache hit within the TTL skips the backend call.

### 6.5 Rotation

- Backends rotate secrets on their own schedule. Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.
- For versioned backends, a reference may pin a version or follow the latest; following the latest means the next resolution after a rotation returns the new value.

### 6.6 Access policy

- A connection has a **usage policy**: which repositories and which environments may reference it (`all repos in org`, a selected list, or `environment-restricted`).
- Managing connections and policies requires org-owner permission; referencing a connection requires that the repo/environment be permitted by the policy.

### 6.7 Passthrough & tooling

- Some tools authenticate to the backend directly. A job may request **passthrough**: instead of a resolved value, Gitea provides the job a short-lived backend **token/lease** for the connection, so the tool can read what it needs itself. Passthrough is available to any job that may use the connection.

### 6.8 Observability & API

- Resolution events (connection, path, cache hit/miss, lease) are recorded; the job summary lists which references a job resolved.
- New endpoints under `/orgs/{org}/actions/secret-backends/…`; management requires org-owner.

## 7. Security considerations (addressed)

- **No persistence:** resolved values are injected into the job and not written to Gitea's own secret store.
- **Masking:** resolved values are masked in logs like any secret.
- **Credentials at rest:** connection auth material is encrypted with `SECRET_KEY`.
- **RBAC:** connection/policy management requires org-owner.
- **Audit:** resolution and config changes are recorded (6.8).

## 8. Rollout plan

- **1.29, behind `[actions] EXTERNAL_SECRETS = false`.** Vault + one cloud backend, references, leases/caching, rotation, policy, passthrough. Dogfood our Vault.
- **1.30.** More backends, per-reference version policy, richer audit.

## 9. Metrics

- Orgs using backends; references resolved; cache hit ratio; lease usage.
- Rotation-to-effect latency.
- Zero cross-repo, scope, or rotation incidents (security review).

## 10. Open questions

- Cache TTL default vs backend load.
- Whether passthrough should be opt-in per connection.
- Version-pinning UX.

## Appendix A — Design partners

| Organization | Contact | Size | Driver | Pilot |
|---|---|---|---|---|
| Aether Payments | platform lead | ~300 | Vault-backed CI | Yes (1.29) |
| Halvorsen Robotics | SRE | ~120 | Leased credentials | Yes (1.29) |
| Beacon Health Co-op | security eng | ~180 | Rotation honored | Yes (1.29) |
| Meridian Freight | platform lead | ~250 | KMS integration | Interested |
| Larch & Finch Retail | secops | ~500 | Azure Key Vault | Interested |
</prd>
