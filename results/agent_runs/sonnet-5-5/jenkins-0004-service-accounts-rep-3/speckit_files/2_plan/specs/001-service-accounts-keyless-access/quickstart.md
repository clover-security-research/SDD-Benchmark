# Quickstart: Validation Guide

**Prerequisites**: JDK 17, Maven; repo built (`mvn -Pquick-build clean install -DskipTests` at root). Integration tests use `cloudbees-folder` and a local fake OIDC issuer (no network).

**Run tests**
```
mvn -pl core test -Dtest='jenkins.security.serviceaccount.*Test'
mvn -pl test test -Dtest='jenkins.security.serviceaccount.*Test'
```

**Manual run**: `mvn -pl war jetty:run` (or `mvn hudson-dev:run` per CONTRIBUTING), enable a security realm + matrix, create a folder `team-payments`.

| # | Scenario | Expected |
|---|---|---|
| 1 | Create `deployer` (Read/Build/Cancel) + shared folder grant; create static token | Token shown once; builds in both folders succeed; configure / ungranted folder / admin page denied (US1, SC-002) |
| 2 | Register GitHub preset; exchange valid token (repo/branch match) | `200` with token, expiry, account, rule (US2) |
| 3 | Wrong aud / expired / bad signature / unknown issuer / no matching rule | No token; `403` (`no matching rule` for verified, generic otherwise) |
| 4 | PR token with only a `main` rule; then add PR rule | No match; then matches only the PR rule with limited scope (US3) |
| 5 | GitLab + GitHub tokens for same repo through one rule | Both match (US4) |
| 6 | Failed exchange; view history as read-only member; tester | Per-rule reasons, claims visible; no token issued; no edit (US5) |
| 7 | Disable account / delete rule / remove permission / restart controller | Next request with prior tokens rejected; state survives restart (US6, SC-005, SC-007) |
| 8 | 256 concurrent exchanges same run; ≥10 min reuse boundary | All succeed, one shared token (US7, SC-006) |
| 9 | Start builds with each token type | Cause shows account (+ provider/repo/branch/workflow/run); change record present (US8) |
| 10 | Load: 4,000 calls/min with a token | No writes to account config files (SC-008) |
| 11 | Lower max lifetime; Import from user | Tokens capped; proposal bounded by importer; user untouched (US9) |

See [contracts/](contracts/) and [data-model.md](data-model.md) for formats.
