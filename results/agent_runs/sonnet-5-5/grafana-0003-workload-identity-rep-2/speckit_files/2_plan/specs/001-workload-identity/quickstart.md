# Quickstart: Validating Workload Identity

## Prerequisites
- `make run` (backend) with in `conf/custom.ini`: `[feature_toggles] workloadIdentity = true` and `[workload_identity] enabled = true`.
- For a local stub issuer: `go test ./pkg/services/workloadidentity/...` provides one; for manual runs use any OIDC issuer you control and add its address to `[workload_identity] allowed_networks` if it is private.

## Automated checks
```bash
go test ./pkg/services/workloadidentity/... ./pkg/services/authn/clients/ -run 'WorkloadIdentity|Exchange|Issuer|Revocation'
go test -run TestIntegrationWorkloadIdentity ./pkg/services/workloadidentity/store/
pnpm exec jest --no-watch public/app/features/serviceaccounts
make lint-go && pnpm typecheck
```

## Scenarios
1. **US1**: create a service account, add a GitHub policy (`repository` equals `org/repo`, role mapping `contains(ref,'main') && 'Admin' || 'Viewer'`); exchange with a stub-issued token → expect `expires_in=3600`, role per ref; call `GET /api/dashboards/home` with the token; confirm it is absent from the *Tokens* tab.
2. **US2**: exchange a token with a mismatching repository → expect the `invalid_grant` description in [contracts](./contracts/http-api.md); expired token → signature/expiry message only.
3. **US3**: Check issuer on a private stub (fails until `allowed_networks` set); pasted key set exchange makes no outbound request.
4. **US4/FR-005**: unconditioned self-managed GitLab policy accepted; unconditioned GitHub policy rejected (400).
5. **US5**: perform >500 exchanges, wait for pruning, confirm 500 remain; run Check policy on an entry, confirm no new history row or token.
6. **US6/SC-007**: disable service account → new exchange fails immediately, outstanding token rejected within 60 s.
7. **US7**: confirm request log lines carry `repository`/`ref`/`run_id`, and `/metrics` shows `grafana_workload_identity_*`.
8. **Security**: token with `X-Grafana-Org-Id` of another org → rejected; mapping yielding Admin on an Editor SA → `role=Editor`, `role_capped=true`.
