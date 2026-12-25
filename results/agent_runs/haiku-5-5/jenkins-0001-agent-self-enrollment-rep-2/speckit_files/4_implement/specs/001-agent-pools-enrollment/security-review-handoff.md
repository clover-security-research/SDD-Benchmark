# Security Review Handoff: Agent Pools & Self-Enrollment

**Feature**: [spec.md](./spec.md) | **Tasks**: [tasks.md](./tasks.md) (T084) | **Research**: [research.md](./research.md) (Open Risks)

This note lists what a security reviewer must look at before merge. Each item names the code that implements it.

## 1. Change to core agent authentication (research R-2)

- `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java`: new protected hook `secretOf(String)`. `JnlpAgentDatabase.getSecretOf` now asks every receiver first and falls back to `SLAVE_SECRET.mac(name)`.
- `core/src/main/java/jenkins/agents/pools/PoolAgentJnlpReceiver.java`: returns the per-enrollment secret for nodes that carry `PoolAgentProperty`. Its lifecycle callbacks are no-ops, so `DefaultJnlpSlaveReceiver` still handles the connection.
- Review: non-pool agents must still authenticate with the deterministic secret. Regression run: `hudson.slaves.*Test`, `jenkins.agents.**`, `jenkins.slaves.**`, `hudson.cli.*Test` (see the final report for the result).

## 2. Unauthenticated write endpoint (FR-016, FR-013, FR-017)

- `POST /agent-pools/<pool>/enroll`: `core/src/main/java/jenkins/agents/pools/EnrollmentEndpoint.java`, routed from `AgentPool.doEnroll`.
- CSRF exemption limited to this path shape: `EnrollmentCrumbExclusion.java`.
- Check order is in `EnrollmentService.enroll`: token (401), ceiling (409), hook (403/503), commit-time re-checks (409). Failed token lookups are rate limited per source address (`EnrollmentRateLimiter`, 30 per minute).
- The token value is never logged, never stored and never echoed. Stored: SHA-256 hash and a six-character prefix (`EnrollmentToken`).

## 3. Admission hook: outbound requests (SSRF, FR-030 to FR-032)

- `AdmissionHookClient.java` calls any `http` or `https` URL the controller can reach, follows redirects, and applies a 10-second timeout.
- No restriction on internal addresses in v1 (spec Assumptions). Decide whether to block link-local and metadata addresses.
- The shared secret goes in `X-Jenkins-Pool-Hook-Secret`. It is stored as `hudson.util.Secret` and never displayed after save.
- The Test hook action returns status, headers and a 2 KB body to maintainers only. It creates no agent and uses no token.

## 4. Source address behind a reverse proxy (FR-013)

- The rate limiter and Activity use `request.getRemoteAddr()`. Behind a proxy, every machine shares the proxy address, so the limiter counts all failed lookups together. Decide whether to honour `X-Forwarded-For` through the instance's proxy trust setting.

## 5. Token lifetime and rotation

- Tokens are random (256 bits), prefixed, hashed, revocable and use-limited. Revocation does not disconnect agents.
- Not implemented: automatic default-token rotation one day before expiry (FR-012). The new value could not be shown to a maintainer without storing it. Decide whether to add a rotation that shows the new value once.

## 6. Activity log content (NFR-004, FR-036, FR-041)

- `ActivityLog` writes only whitelisted fields. The token creator, source address, facts and hook body are removed from the views and API for readers who are not maintainers.

## 7. Placement and UI fallbacks (research R-10, T084)

- The dashboard side-panel placement was not verified. The entry points are the Manage Jenkins link (`AgentPoolManagement`, which redirects to `/agent-pools/`) and the root page itself.
- The management link uses the URL name `agent-pools-admin` so that it does not collide with the `agent-pools` root action.
