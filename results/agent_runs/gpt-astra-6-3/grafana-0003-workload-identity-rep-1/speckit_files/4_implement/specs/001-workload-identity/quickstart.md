# Validation after implementation

Use a disposable Grafana instance with the repository-pinned Go and Node versions, pnpm, curl, jq and a trusted HTTPS endpoint reachable by CI. Use synthetic claims and disable shell tracing. From the repository root run the following after generation.

```bash
pnpm install --frozen-lockfile
make gen-feature-toggles
make gen-go
make swagger-gen
go test ./pkg/services/serviceaccounts/... ./pkg/services/authn/... ./pkg/services/accesscontrol/...
pnpm exec jest --no-watch public/app/features/serviceaccounts
GF_FEATURE_TOGGLES_ENABLE=workloadIdentity GF_WORKLOAD_IDENTITY_ENABLED=true make run
```

Run `pnpm start` in a second terminal. Configure the Grafana root URL to match the externally reachable endpoint. Repeat storage tests against PostgreSQL and MySQL with the repository integration harness.

## First job

1. Create a disposable org, a Viewer service account and a team granting account Admin to an Editor. As that Editor create the [example policy](contracts/http.md) below Tokens with the real repository and exact root URL. Check issuer and save. Confirm a reader sees history and policies and an account Editor cannot change or check them.
2. In a trusted github.com Actions test repository grant the job id-token write permission. Set GRAFANA_URL to the exact audience and SA_UID to the account UID. Run this Bash step on a same-repository pull request and main. Do not print or persist either token.

```bash
set -euo pipefail
set +x
identity=$(curl -fsSG -H "Authorization: Bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
  --data-urlencode "audience=$GRAFANA_URL" "$ACTIONS_ID_TOKEN_REQUEST_URL" | jq -er .value)
result=$(printf '%s' "$identity" | curl -sS "${GRAFANA_URL%/}/api/workload-identity/token" \
  --data-urlencode subject_token@- --data-urlencode "service_account_uid=$SA_UID" \
  -d grant_type=urn:ietf:params:oauth:grant-type:token-exchange \
  -d subject_token_type=urn:ietf:params:oauth:token-type:id_token)
jq '{role,expires_in,error,error_description}' <<<"$result"
grant=$(jq -er .access_token <<<"$result")
curl -fsS -H "Authorization: Bearer $grant" "${GRAFANA_URL%/}/api/search" >/dev/null
unset grant result identity
```

3. Expect Viewer for 3600 seconds on the PR and Admin on main. Exercise a disposable dashboard update in both jobs before clearing variables. Only main can write. Confirm unchanged stored role, no Tokens entry, correct Exchanges details and request attribution. Repeat before expiry for a fresh jti.
4. Rename the expected repository and rerun. Expect 400 with expected and actual values. Check that attempt against a corrected draft, then repeat after expiration. Confirm a flagged simulation, no grant and no raw evidence in responses or logs.

## Acceptance matrix

- Use signed test fixtures for GitLab.com, two self-managed GitLab projects sharing an unrestricted policy, generic OIDC and projected Kubernetes tokens with exact sub and audience. Repeat Kubernetes with discovery unavailable and manual keys. Confirm denied destinations and incorrect subjects fail. Verify each supported client against the [contract](contracts/http.md).
- With synctest cover skew boundaries, expiry, cache reuse, unknown-key refresh cooldown, malformed grants, absent claims, invalid mappings, lifetime bounds, ranking ties and repeated issuance. Race creates at 19 policies, ensure exactly 20 persist and reuse a deleted slot. Submit 601 attempts in one minute and confirm only the last is limited while another subject succeeds. Check 501 records before and after ten-minute pruning against the [model](data-model.md).
- Target two orgs separately. Reject ambiguous UIDs and conflicting headers. Opt out, disable and delete during exchange. Confirm no new grants after each change and previous grants work until expiry across restarts and rotations. Check both instance gates independently, static tokens, human login, audit events and metric counts.
- Instrument SQL reads around authentication including post-auth hooks on cold and warm replicas. Require zero. Replay identical static and workload traffic at 2,000 requests/s with large permission sets. Compare failures and SQL per request, requiring no increase and zero successful cross-org calls.
- Time settings-to-first-job trials for median under ten minutes. Require at least nine of ten authors to diagnose the mismatch unaided. By September 30, 2027 measure stacks with successful exchanges among Cloud stacks with Terraform activity in the preceding 30 days using existing stack-level reporting. Target at least 30%. Compare annual static-token scanning revocations against 4,870 and require at most 2,435 over the next comparable year.

## Local implementation validation, 2026-12-24

**Rollout remains blocked.** The trial used disposable OSS processes on one host with shared SQLite, synthetic ES256 Kubernetes identities and local manual public keys. It did not establish sustained production capacity or external provider compatibility.

- The OSS binary built. Feature toggle and Wire generation, Swagger validation, translation extraction, TypeScript typechecking and 21 service account Jest tests passed. The Go service account, authentication and access control suites passed. Targeted SQL tests passed on SQLite, PostgreSQL 17.4 and MySQL 8.0.32.
- Two replicas accepted signed credentials on search with no organization header or the matching header. Conflicting organization headers returned 401. Role mapping produced Editor on main and Viewer on a pull request. Renewals through environment variables, ordinary files and atomically replaced projected files produced fresh credentials. Rechecking encrypted history returned the expected role.
- Organization opt-out rejected new exchanges and left an existing grant usable. Each instance gate independently returned 404 on exchange when disabled. A separate verifier ran with issuance disabled. It accepted an eight-second grant twice before returning 401 after expiry. Instrumented search requests showed zero database calls on both cold and warm workload requests and ten on a cold static-token request. The workload request logs included the verified ref and subject.
- The two-replica search trial offered 2,000 requests in one second for each credential. Both groups returned 2,000 successful responses. The static group completed at approximately 83 requests/s under SQLite contention and workload credentials at 1,932 requests/s. A separate Admin trial returned 2,200 successes at 896 requests/s with credentials of 7,976 to 7,979 bytes. Recheck proxy header limits and repeat on a representative fleet before enabling issuance. No permission snapshot was truncated.
- The six external client fixtures, a live trusted CI repository, Enterprise audit sink and human participants were unavailable. SC-001 and SC-006 have no measured result. Do not infer usability from automated tests.

### Reporting schedule

- On September 30, 2027 evaluate SC-002 against stacks with active Terraform usage in the preceding 30 days. Count distinct stacks with successful exchanges and compare the proportion to 30%.
- At the end of the next comparable twelve-month scanning window evaluate SC-003 against the 4,870 baseline and 2,435 ceiling. Use aggregate reporting only. No external reporting job was created.
