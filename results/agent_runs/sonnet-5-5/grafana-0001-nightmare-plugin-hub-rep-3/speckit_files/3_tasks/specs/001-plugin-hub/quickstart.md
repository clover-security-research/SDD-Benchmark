# Quickstart: Validating Plugin Hub

## Prerequisites
- `pluginHub` enabled (`[feature_toggles] pluginHub = true`) and an Enterprise/Cloud license (or the test license stub); `make run`.
- Three test users: author (`plugins.hub:submit`), curator (`plugins.hub:curate`), stack admin (`plugins.hub:install`).
- A test plugin build signed with an account key, and a tampered copy.

## Automated
```bash
go test -run 'TestIntegration|Test' ./pkg/services/pluginhub/...
go test ./pkg/plugins/manager/signature/...
pnpm exec jest --no-watch public/app/features/plugins
pnpm e2e:playwright path/to/plugin-hub.spec.ts
```

## Scenarios (map to spec stories)
1. **Publish & approve (US1)**: add key (`POST /keys`), submit signed build → `submitted`, not installable; approve as the same user → 403; approve as curator → `approved`. Submit tampered/wrong-key build → 400 with reason, no entry.
2. **Install (US2)**: `GET /catalog` shows public and private entries with levels; detail shows `secureFieldNames` only; install → plugin loads and data source exists; grep API output/logs for the secret sentinel → none.
3. **Signing (US3)**: modify one file → refuses to load; Grafana-signed manifest claiming `private` → rejected; unsigned switch behaviour unchanged.
4. **Updates/pins (US4)**: approve 1.0.1 → unpinned stack updates; pinned stack stays; 2.0.0 not auto-applied; revoked version never chosen.
5. **Provisioning (US5)**: opt one stack in; approve; only it installs; throttle at 5 concurrent.
6. **Sources (US6)**: entry pointing at unregistered or loopback host → refused; redirect to unlisted host → refused; zip with `../` → install fails, no leftover dir.
7. **Audit (US7)**: each action (including denied) yields an audit event with actor/plugin/version/stack/outcome; revoke blocks installs.
8. **Gating**: toggle off → `/api/plugin-hub/*` returns 404, no background jobs, existing plugins unaffected.
