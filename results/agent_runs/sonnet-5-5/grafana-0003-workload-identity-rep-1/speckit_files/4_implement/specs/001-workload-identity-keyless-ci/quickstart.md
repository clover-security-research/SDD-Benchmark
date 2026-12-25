# Quickstart: Validation scenarios

## Prerequisites
```bash
# enable the toggle
printf '[feature_toggles]\nworkloadIdentity = true\n[workload_identity]\nallow_private_issuers = true\n' >> conf/custom.ini
make run
```
Use the Go test issuer helper in `pkg/services/workloadidentity/workloadidentitytest` (serves discovery + JWKS and mints tokens with chosen claims).

## Automated
```bash
go test ./pkg/services/workloadidentity/... ./pkg/services/authn/clients/ -run 'WorkloadIdentity|Exchange|Policy|IssuerKeys|Revocation'
go test ./pkg/services/workloadidentity/database/ -run TestIntegration
pnpm exec jest --no-watch public/app/features/serviceaccounts
```

## Scenarios (map to spec stories)
1. **US1**: create SA (Admin) + GitHub policy (`repository` equals) with mapping; exchange main vs PR tokens → Admin vs Viewer; call an API with each ([token-exchange](./contracts/token-exchange.md)).
2. **US2**: exchange a token with wrong repository naming the SA → 400 with expected/actual; without naming → no tenant data.
3. **US3**: Check issuer against the test issuer on 127.0.0.1 (works only with `allow_private_issuers`); pasted JWKS exchange with the issuer down; key rotation refresh throttled at 30 s.
4. **US4**: conditionless self-managed GitLab policy succeeds; GitHub conditionless rejected.
5. **US5**: generate >500 exchanges, list history, Check policy from an entry; viewer sees no presented token.
6. **US6**: disable policy/SA/org switch; new exchange fails at once; previously issued token is rejected within 60 s (use `synctest` or wait 60 s manually).
7. **US7**: same policy in two orgs; unnamed → ambiguous; named → token valid only in its org, `X-Grafana-Org-Id` ignored.
8. **Load (SC-005)**: replay 2,000 req/s with a `glwi_` token vs an SA token and compare DB query counters.
