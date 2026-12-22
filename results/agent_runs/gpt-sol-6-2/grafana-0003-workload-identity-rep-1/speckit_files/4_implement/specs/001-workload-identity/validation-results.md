# Workload identity local validation

| Check | Result |
|---|---|
| Feature toggle and Wire generation | `make gen-feature-toggles` and `make gen-go` passed. Bootstrap Wire contains the workload identity service and client registration. |
| Go unit and scoped API contracts | Settings, policy validation, JOSE verification, issuance and role intersection, org selectors, the OAuth form contract, scoped management, dry runs, history, and audit and metrics registration passed with Go 1.27.4. |
| SQLite, PostgreSQL 17.4, MySQL 8.0.32 | Policy storage, concurrent account cap, disablement, exchange selection, shared subject throttling and issuer refresh coordination, instance disablement, history retention, and account deletion passed on all three engines. |
| Service account frontend | 21 Jest tests passed, including the existing service account pages, scoped policy controls, presets, default audience, issuer checking, dry-run token clearing, and Exchanges. The root TypeScript check passed. |
| Local Grafana process and TLS issuer fixture | Exchange without a session, scoped and unscoped selection, Bearer and Basic dashboard reads, Admin write, Viewer write denial, cross-org rejection, safe failure reasons, scoped history, dry-run without history, and account, policy and organization disablement passed. Existing credentials survived disablement and a server restart. A static token and interactive Basic auth continued to work. |
| Backend build | The OSS Grafana binary built with Go 1.27.4 and started on the fixture database. |

Frontend verification used the installed Node.js 22.20.0 and pnpm 12.21.0. The disposable backend used a minimal static root so plugin scanning did not traverse the monorepo pnpm symlinks. The Grafana API used loopback HTTP and the fixture OIDC issuer used TLS with an explicitly approved loopback destination.

The live validation uncovered two authorization gaps. App-platform calls need Grafana service delegation while still enforcing the signed account snapshot. A Viewer ceiling must include managed organization role grants such as dashboard View action sets. Both paths passed the final live run.
