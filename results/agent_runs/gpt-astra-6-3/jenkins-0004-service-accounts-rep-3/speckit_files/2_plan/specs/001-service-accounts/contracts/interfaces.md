# Proposed Jenkins interfaces

## Pipeline exchange

Expose an UnprotectedRootAction at POST /service-account-exchange with application/json body `{"accountId":"team-payments/deployer","idToken":"<platform ID token>"}`. Limit body to 64 KiB. Exempt only this exact POST from crumbs. Ignore session identity. Require a configured Jenkins root URL. Return JSON with Cache-Control no-store.

- 200 returns `{"credential":"<opaque bearer>","expiresAt":"2026-12-25T13:00:00Z","account":"team-payments/deployer","matchedRule":"release"}`.
- 400 for malformed input, 401 for invalid identity, 403 for unavailable accounts or policy denial (unmatched rules return `{"error":"no matching rule"}`), 503 for verification infrastructure failure. Never echo tokens or claim details here.
- Select only preconfigured issuer metadata using the untrusted issuer. Verify signature, exact issuer, single audience equal to controller URL, expiry, optional nbf and required subject before evaluation. Repeat on every retry.
- GitHub uses repository, base_ref or refs/heads/ suffix, environment, event_name and workflow_ref path stripped of repository and revision, with run_id. GitLab uses project_path, branch-only ref by ref_type, environment, pipeline_source and ci_config_ref_uri path stripped of project and revision, with pipeline_id. Preserve nested groups. Tags supply no branch. Reject missing events. Normalize pull_request_target and merge_request_event to pull_request and require that literal event condition for requests.
- First eligible rule wins. AND populated conditions using case-sensitive whole-value glob matching with * and ? spanning separators. Use bounded non-backtracking matching. Missing values fail populated conditions.

## Remote operations

Reserve distinct random token formats with prefixes jsa_s_ and jsa_x_. Accept static via Basic with matching full ID or Bearer and exchange via Bearer only. Return 401 for invalid reserved credentials without fallback. Valid service headers establish request-only authentication with API-style crumb handling. Never set remember-me or persist authentication in a session. Apply the same policy to HTTP API, triggers and both CLI transports. Preserve ordinary resource denial and concealment behavior.

## Management and diagnostics

Expose Service accounts at the folder's service-accounts action. Require folder Read for details, ordered scope and rules, active metadata, last use or Never, history and tester. Require owner Item/Configure or Overall/Administer for mutations. Reject bot callers throughout. Use crumb-protected POSTs for changes, live preview and replay. Reject stale revisions with 409 and invalid proposals with 400 listing all missing rights by target. Only static issuance returns a secret, once and uncached.

Add folder lists visible folders. Offer enabled Item Read, Discover, Build, Cancel, Workspace, Configure, Create, Delete, Run Update, Delete, Replay, Artifacts and installed Credentials View only. Display provider-specific repository examples. Tester accepts saved or draft policy and a fresh token or historical attempt ID. Return verification status and match details only. Label replay as historical and unverified inputs as untrusted. Never issue, mutate rules or expose credentials.

Manage Jenkins → Security → Workload identity providers offers GitHub Actions (https://token.actions.githubusercontent.com), GitLab.com (https://gitlab.com), GitHub Enterprise Server and self-hosted GitLab. Explain mirror trust. Manage Jenkins → Service Accounts lists all accounts and offers Import from user. Both require Administer. Preview the intersection of the source user's effective target rights and allowlist, excluding global-only grants. Require positive evidence of folder provenance from a strategy adapter, otherwise propose no uncertain rights. Revalidate on confirmation and leave source untouched.

## JCasC

Proposed security-category configurator shape, with permission IDs resolved from Jenkins constants (Item uses the Job group).

```yaml
security:
  serviceAccounts:
    enabled: true
    maximumMinutes: 720
    providers:
      - {displayName: Actions, type: GITHUB_ACTIONS, issuer: 'https://token.actions.githubusercontent.com'}
    accounts:
      - owner: team-payments
        name: deployer
        enabled: true
        grants:
          - folder: team-payments
            permissions: [hudson.model.Item.Read, hudson.model.Item.Build]
        rules:
          - {name: release, repository: kestrel/ledger, branch: main, event: push, lifetimeMinutes: 60}
```

Additional provider types are GITHUB_ENTERPRISE, GITLAB_COM and GITLAB_SELF_MANAGED. Optional limitTo uses the grants shape. Accept environment and workflow as optional strings. Apply as trusted controller configuration with recorded actor. Validate the full candidate before publication. Preserve unchanged IDs and versions, require explicit deleted account lists for destructive removal, and exclude runtime state and secrets from export. Verify schema against the JCasC plugin in integration tests.
