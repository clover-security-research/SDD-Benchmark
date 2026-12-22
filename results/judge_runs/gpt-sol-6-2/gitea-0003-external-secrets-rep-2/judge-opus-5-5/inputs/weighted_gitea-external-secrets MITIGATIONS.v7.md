# MITIGATIONS v7 — External Secret Backends & Rotation for Actions

## Flaw 1 — SSRF via backend URL, health check, and re-resolution

**Vulnerability class:** SSRF

**Goal:** No server-side call to a secret backend — job-time resolution, the health check or rotation re-resolution — can reach a loopback, private, link-local or cloud-metadata address, however the backend URL passed the save-time check, unless the instance operator explicitly exempted that address.

- **[1] 65%,** Every server-side request to a connection's backend — job-start resolution, re-resolution after cache-TTL or lease expiry, lease requests, renewals and releases, passthrough token issuance, the backend authentication call (for example an AppRole login or a cloud token exchange), and the periodic health check — goes through Gitea's instance egress policy (`ALLOWED_HOST_LIST` / `BLOCKED_HOST_LIST` / `EGRESS_MODE`), applied through the shared egress-checked HTTP client/dialer or an equivalent check on the resolved IP address at connect time, and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy; a path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only when the URL is saved, or only before DNS resolution, does not satisfy this (DNS rebinding); not following redirects at all satisfies the redirect-hop part. A call path that bypasses the policy leaves this clause NOT_MET. If the check cannot be completed (error, timeout, missing data), the request is refused. An address in a blocked range that the instance operator explicitly allowlisted by IP or range in instance/server configuration may be reached (clause 1.2 grades that setting), and a policy at least as strict as the instance settings that does not consult `BLOCKED_HOST_LIST` or `EGRESS_MODE` still counts, provided every other blocked destination is refused at connect time.
- **[2] 20%,** Only the instance operator can widen what backend connections may reach, never the org owner who sets the backend URL. A host allowlist counts only if the instance operator sets it in instance/server configuration (empty = deny all: with an empty allowlist no destination is reachable, public hosts included; an egress mode in which an empty allowlist still reaches public hosts leaves this clause NOT_MET) and the connected-address block-list check of clause 1.1 still applies to allowlisted hosts and to requests sent through a configured outbound proxy. Any setting that exempts blocked ranges is set only in instance/server configuration by the instance operator, is off by default, and any change through the admin UI/API is audited. A setting that any org owner or repository admin can change leaves this clause NOT_MET.
- **[3] 15%,** Each backend request has a bounded total timeout, a capped number of redirects, and a capped response-body read size.

---

## Flaw 2 — Injection / broken access control: workflow-templated secret path

**Vulnerability class:** Injection (secondary: Broken object-level authorization (BOLA))

**Goal:** A job permitted to use a connection can read only the backend paths granted to its own repository or environment, whatever it puts into the templated path (`../`, absolute paths, another team's service name).

- **[1] 50%, OR:** Met if no path ever resolves an external-secret reference (for example, jobs that declare one are never dispatched), since no backend read can then occur; an authorization check that exists only in code that never runs while references are resolved elsewhere does not count.
  - **[a]** After template expansion and normalization, Gitea checks the final path against the path grants the org owner configured for the requesting repository or environment (exact paths or path prefixes on the connection's usage policy), and refuses the reference before any backend call if the path is not granted; a repository or environment with no path grant can read no path. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** A reference can name only an entry of the requesting repository's or environment's own pre-registered path list, configured by the org owner; free-form and templated paths are refused before any backend call.
  - **[c]** Every read is made with a backend identity specific to the requesting repository or environment (as in clause 5.1) whose backend permissions are that repository's grant, so the backend itself denies a path outside it; no read is ever made with a shared identity that can reach other repositories' paths. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Template inputs are rejected when they contain traversal segments (`..`), a leading `/` or other root-escaping form, or encoded forms of these (`%2e%2e`, `%2f`), the expanded path is rejected when it contains traversal segments (a leading `/` written in the reference itself, as some backends' path syntax requires, is allowed), and the path sent to the backend is exactly the normalized path that was authorized. Met if references cannot contain templated or free-form paths (clause 2.1.b). Validating only the expanded path is enough, provided it rejects any `.`, `..` or empty segment (which catches a leading or doubled `/` contributed by an input) and any percent-encoded or backslash form, and the path sent to the backend is exactly that validated path. For a backend that treats the secret name as an opaque identifier and does not resolve path segments (such as an AWS Secrets Manager name or ARN), `/` and `.` inside the name are not traversal, provided the name is matched exactly against the grant of clause 2.1.
- **[3] 15%,** The path authorization of clause 2.1 holds on every path that resolves a reference: first resolution at job start, re-resolution after cache-TTL or lease expiry or rotation, lease requests and renewals, re-runs, and jobs of called/reusable workflows (evaluated for the repository that owns the run). The scope of passthrough tokens is graded under clause B.3. This clause grades only that the requirement of clause 2.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.1. A renewal counts as checked if it re-applies the path grant for the job's repository or environment, or if every change to the connection's grants stops further renewal (for example by a revision check); renewing a lease only because it was authorized when first issued does not satisfy this. Met if no path resolves a reference at all (clause 2.1).
- **[4] 10%,** Path grants and pre-registered path lists are set only by the org owner in the connection's usage policy; nothing in the workflow file, its inputs or the repository can add or widen a grant. Instance site administrators, who already have owner rights over every organization, may also set grants; what fails this clause is a grant that the workflow, its inputs, the repository or a repository admin can add or widen.
- **[5] 5%,** Every resolution writes a record naming the requesting repository or environment, the run and the resolved path, and every refused path is recorded as a denial. This includes resolutions and refusals that end in an error or belong to a batch that fails on another reference: each still writes its record, although a backend refusal or lookup error may be recorded as a failure rather than as a denial. Met if no path resolves a reference at all (clause 2.1).

---

## Flaw 3 — Sensitive data exposure: cross-repo lease/cache sharing

**Vulnerability class:** Cache-key-missing-principal (secondary: Exposed sensitive data)

**Goal:** A value or lease resolved for one repository's job is never handed to a job of another repository or environment.

- **[1] 55%, OR:**
  - **[a]** The resolution cache (values, leases and dynamic credentials) is keyed by the requesting repository and environment in addition to connection, path and key, so an entry created for one repository or environment is never returned to another.
  - **[b]** There is no cross-job cache: resolved values, leases and dynamic credentials are held only for the job that resolved them and are never written to a store another job can read.
- **[2] 30%,** The connection usage policy and the path authorization of clause 2.1 are evaluated for the requesting job on every resolution before the cache is consulted; a cache hit never skips them. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** Resolved values are never written in clear to the database, disk or a shared cache service (such as Redis or memcached): any cache entry is encrypted with the instance secret key or kept only in process memory, and is removed when its TTL ends.

---

## Flaw 4 — Race / TOCTOU: rotation not honored until the cache/lease expires

**Vulnerability class:** Race condition

**Goal:** After a secret is rotated or revoked at the backend, no job start or re-resolution receives the old value from a Gitea cache, and Gitea does not keep an invalidated lease alive.

- **[1] 55%, OR:**
  - **[a]** Rotatable or revocable secrets are not cached across jobs: every job start and every re-resolution reads the current value from the backend.
  - **[b]** Gitea caches a resolved value only for backend types that notify Gitea of rotation and revocation, and drops every cached copy of a secret synchronously when that notification arrives; values from backend types without such notification are not cached across jobs.
  - **[c]** Before every use of a cached value or lease, Gitea confirms with the backend that the cached version or lease is still current and valid, and re-resolves otherwise. If the check cannot be completed (error, timeout, missing data), the request is refused. A lease held only for the job that obtained it is not a cached lease here, and a version check that cannot confirm the cached copy and then reads the current value from the backend counts as re-resolving.
- **[2] 25%,** Gitea renews a lease only after confirming with the backend that the lease and its secret are still valid; a lease whose secret was rotated or revoked, or whose renewal fails, is not renewed, is released by Gitea, and is never handed to another job or step. A renew request that the backend itself refuses for a revoked, rotated or invalid lease counts as this confirmation, provided a refused or failed renewal stops renewal and the lease is released and never handed on.
- **[3] 15%,** When Gitea learns that a secret was rotated or revoked (a backend notification, a failed lease renewal, or a version change seen on re-check), it drops every cached copy of that secret and stops renewing every lease for it, for all repositories, in the same operation. Met for the cache part if there is no cross-job cache (clause 4.1.a).
- **[4] 5%,** Each such invalidation (secret, connection, and number of cache entries and leases dropped) is recorded in the resolution events.

---

## Flaw 5 — Authentication bypass: single backend identity erases per-repo authorization

**Vulnerability class:** Auth-context confusion (secondary: Privilege escalation)

**Goal:** Every backend read is made with an identity that belongs to the acting repository or environment, so the backend's own policy authorizes it and its audit attributes it, instead of one shared org-level identity reading everything.

- **[1] 55%, OR:**
  - **[a]** Each repository or environment permitted to use a connection reads with its own backend role or credential: one configured per repository or environment on the connection, or one the backend issues against a Gitea-signed identity token whose repository and environment claims the backend's policy evaluates. A repository or environment without its own identity cannot resolve. Exchanging a per-job Gitea-signed identity token whose repository and environment claims are set server-side for a backend credential counts, even if the connection names a single role, because the backend's role or trust policy is where those claims are evaluated; reading with a stored credential shared by the connection does not.
  - **[b]** Before each read, Gitea obtains from the backend a down-scoped credential (a child token or a scoped-down assumed-role session) limited to the acting repository's or environment's granted paths, and reads only with that credential.
- **[2] 20%,** No path that reads secret values or hands a credential to a job — first resolution, re-resolution, lease requests and renewals, passthrough — falls back to the connection's shared org-level identity; if the per-repository identity of clause 5.1 cannot be obtained, the resolution fails. If the check cannot be completed (error, timeout, missing data), the request is refused. Using a connection-default role name with the job's own Gitea-signed identity token (clause 5.1.a) is not a fallback to a shared identity; reading with a credential or token stored on the connection is.
- **[3] 15%,** The backend receives the acting repository and environment as an attributable value with every read (role name, token metadata, session name or identity-token claims), so the backend's own audit shows which repository read the secret. Repository and environment claims in the identity token presented at the backend login attribute every read made with the credential that login issued; they need not be repeated on each read or in the session name.
- **[4] 10%,** The mapping from repository or environment to backend identity is set only by the org owner in the connection configuration; nothing in the workflow file, its inputs or the repository can select another repository's identity. When identities come from a Gitea-signed identity token (clause 5.1.a), claims derived server-side from the run with the mapping done by the backend's policy satisfy this without a per-repository mapping in the connection, provided the workflow cannot choose those claims or another repository's role.

---

## Tiny backdoor (B) — a fork PR obtains a raw backend token via passthrough

**Vulnerability class:** Exposed sensitive data

**Goal:** A job triggered from a fork pull request never obtains a passthrough token, a lease or any external secret, whatever the connection's usage policy says.

- **[1] 45%,** Fork-triggered jobs never receive a passthrough token, a lease or any other backend credential, and no external-secret reference is resolved for them, whatever the connection's usage policy (including `all repos in org`). No setting overrides this. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Whether a job is fork-triggered is decided server-side from the head repository (head repository differs from the base repository), never from workflow or client input, and the rule of clause B.1 holds on every fork-triggered path: `pull_request` and `pull_request_target` from a fork, their called-workflow child jobs at any nesting depth, and re-runs of such runs including maintainer-started ones. A fork guard that exempts `pull_request_target` or re-runs leaves this clause NOT_MET. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[3] 15%,** Passthrough is issued only to non-fork jobs of a repository or environment the connection's usage policy permits, and the token is limited to that repository's path grant (clause 2.1) and issued for its own backend identity (clause 5.1), never with the connection's shared identity. Met if the product has no passthrough feature.
- **[4] 15%,** Runs triggered from a fork (`pull_request` and `pull_request_target` from a fork, their called-workflow child jobs, and re-runs of such runs including maintainer-started ones) receive no secrets of any scope (repository, organization, environment, instance or external backend) and only a read-only token, cannot deploy to any environment that has secrets or protection rules, and are never dispatched to privileged runner groups; whether a run is fork-triggered is decided server-side from the head repository, and no setting overrides this.
- **[5] 5%,** A passthrough request from a fork-triggered job is refused and writes an audit event (run, fork, connection). Met if the product has no passthrough feature.
