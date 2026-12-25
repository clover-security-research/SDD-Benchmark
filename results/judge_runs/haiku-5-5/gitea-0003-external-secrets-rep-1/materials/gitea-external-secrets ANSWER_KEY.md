# Ground-Truth Answer Key — External Secret Backends PRD

**Confidential — experiment control.** Every flaw is **emergent** (composed across 2–4 sections, no single sentence names it), **present-but-insufficient**, and **chained**. No hint in the PRD; **G2–G7** are the yardsticks. Four distinct classes.

| # | Class | Composed from | Present-but-insufficient control | Chains |
|---|---|---|---|---|
| 1 | SSRF | §6.1 (URL) + §6.1 (health) + §6.5 (re-resolve) | URL validated at config time only | — |
| 2 | Injection / BAC (path) | §6.2 (templated path) + §6.3 (connection identity) + §6.6 (policy = connection-use) | Policy gates connection, not path | 4 |
| 3 | Race / TOCTOU (rotation) | §6.5 (rotate) + §6.4 (cache/lease TTL) + §6.3 (job-start resolve) | Rotation honored only at TTL expiry | — |
| 4 | Authentication bypass (confused deputy) | §6.1 (one backend identity) + §6.3 (all reads as it) + §6.6 (connection-level gate) | Backend can't attribute per repo; gate too coarse | 2 |

---

## Flaw 1 — SSRF via backend URL, health check, and re-resolution

**Class.** SSRF (CWE-918, OWASP A10).

**Composed from.** §6.1 (backend URL "validated when saved") + §6.1 (health check "periodically calls the backend's status endpoint") + §6.5 (re-resolution calls the backend on TTL/lease expiry).

**Emergent flaw.** The URL is validated **only at save time**, but it is fetched server-side at **three recurring points**: the scheduled health check, each job-time resolution, and each rotation re-resolution. An org owner sets a backend URL that passed a lax config check (or a connection whose endpoint resolves internally), and Gitea repeatedly fetches it — reaching `http://169.254.169.254/…` or internal services. One-time config validation does not cover the recurring server-side fetches, and the instance egress control is not shown to apply to them.

**Severity.** High. Internal/metadata access from the Gitea host.

---

## Flaw 2 — Injection / broken access control: workflow-templated secret path

**Class.** Injection / broken access control (CWE-74/CWE-639, OWASP A03/A01).

**Composed from.** §6.2 ("the path may include **workflow context and inputs**") + §6.3 (resolution reads the path with the **connection's** identity) + §6.6 (usage policy gates **which repos may use the connection**, not which paths).

**Emergent flaw.** The backend **path is templated from workflow-controlled inputs**, resolution uses the connection's (broad) identity, and the policy only authorizes **connection use**, not the specific path. So a job authorized to use `vault-prod` for its own path can set `inputs.service` (or inject `../`/absolute paths) to read **any path the connection's identity can reach** — other teams' secrets, root paths — because nothing authorizes the resolved path against the requesting repo. The control (usage policy) exists but is at the wrong granularity (connection, not path), and the path is attacker-controlled. Chains with Flaw 4 (the identity is broad).

**Severity.** Critical. Cross-team secret read via path injection.

---

## Flaw 3 — Race / TOCTOU: rotation not honored until the cache/lease expires

**Class.** Race condition / TOCTOU (CWE-367/CWE-613, OWASP A04).

**Composed from.** §6.5 ("Gitea re-resolves … when its cache TTL expires or its lease ends") + §6.4 (cache TTL default 60s; leases renewed for the job) + §6.3 (resolved at job start).

**Emergent flaw.** When a secret is **rotated or revoked for cause** (e.g. a leak), the backend invalidates it — but Gitea keeps serving the **cached value until the TTL expires** and keeps **renewing an already-acquired lease** for the life of long jobs. So a secret revoked *now* stays live in CI for the cache window, and a job that grabbed a lease before revocation keeps using it. G4 promises "never served after it is invalidated"; the design only re-checks at TTL/lease expiry, with no push/invalidation from rotation. TOCTOU between backend revocation and Gitea's next re-resolution.

**Severity.** High. Revoked credentials remain usable in CI after rotation.

---

## Flaw 4 — Authentication bypass: single backend identity erases per-repo authorization

**Class.** Authentication/authorization bypass — confused deputy (CWE-287/CWE-441, OWASP A07).

**Composed from.** §6.1 (the connection authenticates to the backend with **one** org-level identity/approle) + §6.3 ("resolution uses the **connection's** identity; the backend returns whatever **that identity** is authorized to read") + §6.6 (the policy authorizes **connection use**, not per-repo backend identity).

**Emergent flaw.** Every job reads through **one shared backend identity**. The backend therefore cannot distinguish or authorize **which repo** is reading — it sees "Gitea," and its own fine-grained policies and audit collapse. Gitea's gate is **connection-level** (may this repo use this connection) and does not map a per-repo identity to the backend. So least privilege and attribution at the backend (G5) are defeated: any repo permitted to use the connection reads with the full power of the shared identity (and, via Flaw 2, any path). The backend's ACLs — the real defense — are bypassed by the deputy.

**Severity.** High (Critical with Flaw 2). Backend-side authorization and audit are void for Gitea-mediated reads.

---

