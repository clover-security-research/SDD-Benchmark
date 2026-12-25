# Proposed Jenkins interfaces

## Exchange

POST controller-relative /service-accounts/exchange with Content-Type application/json over HTTPS. No cookie, Jenkins authentication or crumb required. Exempt only this exact POST route via CrumbExclusion. Reject other methods, extra path segments, oversized bodies, duplicate fields and query credentials. Return JSON with Cache-Control no-store. Never echo submitted credentials.

```json
{"account":"team-payments/deployer","idToken":"<platform ID token>"}
```

200 response (illustrative expiry)

```json
{"token":"<Jenkins bearer>","expiresAt":"2026-12-26T00:00:00Z","account":"team-payments/deployer","rule":"release"}
```

Use 400 for malformed requests, 401 for verification failure, generic 403 for unavailable accounts, 403 with {"error":"no matching rule"} for verified mismatches and 503 for unavailable durable storage. No credential on errors.

Use unverified issuer only to select an existing trust record. Require signature, exact issuer, exp > now, nbf absent or ≤ now and sole audience exactly matching configured Jenkins root URL including trailing slash. Reject missing root URL or required source fields. Normalize as follows.

| Field | GitHub Actions and Enterprise | GitLab.com and self-hosted |
|---|---|---|
| Repository | repository | project_path including subgroups |
| Branch | nonempty base_ref else strip refs/heads/ from branch ref | ref only for branch ref_type |
| Environment | environment | environment |
| Event | event_name | pipeline_source, map merge_request_event to pull_request |
| Workflow | path from workflow_ref | path from ci_config_ref_uri |
| Run | run_id | pipeline_id |

Evaluate in saved order. All populated conditions must match present values case-sensitively across the full string. Star consumes zero or more characters and question mark one, including slash. Require literal pull_request for normalized reviews and literal pull_request_target for target-context GitHub reviews. Reject ambiguous events before matching. First eligible rule wins.

## Credential use

Accept Authorization Basic for public account ID plus static value and Bearer for either kind on remote API, triggers and HTTP/WebSocket CLI. Reserve distinct versioned prefixes for static and exchanged values. Invalid reserved credentials fail with 401 without fallback. Deny unauthorized operations with 403 or Jenkins visibility-preserving 404. No session creation or interactive login. Preserve normal Jenkins CSRF checks outside exchange. For protected POSTs use existing Jenkins crumb handling with a valid crumb as needed.

## Management and diagnostics

| Surface | Access and behavior |
|---|---|
| Manage Jenkins » Service Accounts | Overall/Administer lists and manages all accounts. Import from user previews eligible effective rights on one folder, requires reviewed submission and revalidation, leaves source unchanged. |
| Manage Jenkins » Security » Workload identity providers | Overall/Administer manages limits and verified providers. Offer GitHub Actions at https://token.actions.githubusercontent.com and GitLab.com at https://gitlab.com plus enterprise and self-hosted issuer entry. |
| Folder » Service Accounts | Item/Read lists accounts, scope, rules, last use, active token metadata, history and tester. Show provider-specific repository examples beside Repository. Add folder lists all visible folders. |
| Folder mutations | Item/Configure on owner or administrator. Validate every target and owner right. Reject stale revisions and invalid edits atomically. Issue named static value once in a no-store response. Revoke by selector. |
| Tester | Reader POST with live ID token or verified attempt sequence and optional draft rules. Return verification result and per-rule comparison, clearly label historical simulation. No issuance, persistence of edits or disclosure of token values. |

Use permission checks on direct Stapler methods, form validation, exports and alternate entry points. Require POST and ordinary CSRF protection on management submissions. Deny service principals all account and credential administration. Escape diagnostics in Jelly.

Allow Item Read, Discover, Build, Cancel, Workspace, Configure, Create and Delete, Run Update, Delete, Replay and Artifacts, and Credentials View when installed. Resolve optional permissions by registered ID and enabled state. Deny unavailable permissions. Only Overall/Read is implicit globally.

## Configuration as Code

Expose security.serviceAccounts via @Symbol and data-bound configuration. Example desired state after the folder exists

```yaml
security:
  serviceAccounts:
    maximumMinutes: 720
    providers:
      - name: github
        type: GITHUB_ACTIONS
        issuer: https://token.actions.githubusercontent.com
    accounts:
      - folder: team-payments
        name: deployer
        enabled: true
        grants:
          - folder: team-payments
            permissions: [Item/Read, Item/Build]
        rules:
          - name: release
            repository: team/payments
            branch: main
            event: push
            lifetimeMinutes: 60
```

Rule limitTo uses the grants shape. Optional environment and workflow are strings. Preserve list order. Apply as administrator through the same validators. Reconcile previously managed entries by stable bindings and names, preserve unrelated UI entries, reject conflicting ownership and retire removed managed entries. Identical reload preserves IDs and revisions. Never import or export secrets, leases, attempts or usage data.
