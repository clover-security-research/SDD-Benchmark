# Service account interfaces

## Workload exchange

POST `/service-accounts/exchange` relative to the controller context, Content-Type application/json. Only this exact POST is publicly routed and exempted by the exchange crumb exclusion. No session, cookie authentication or redirect. Use bounded input and no-store responses.

```json
{"account":"payments/deployer","id_token":"<platform-issued assertion>"}
```

A successful response is HTTP 200, including on eligible retry.

```json
{"token":"<opaque credential>","expires_at":"2027-03-02T18:00:00Z","account":"payments/deployer","rule":"release"}
```

Use 400 for malformed input, 415 for unsupported media type, 405 for unsupported method, 401 for failed assertion verification, and 403 for unavailable/disabled accounts or denied policy. A verified unmatched assertion returns 403 with `{"error":"no matching rule"}`. Return 503 for transient discovery or persistence failures. Omit secrets and detailed rule diagnostics from errors. Log sanitized denial reasons at FINE.

## Normalization and selection

| Field | GitHub | GitLab |
|---|---|---|
| Repository | repository | project_path, keeping subgroups |
| Branch | base_ref when present, otherwise strip refs/heads/ from a branch ref | ref only when ref_type is branch |
| Environment | environment | environment |
| Event | event_name, including pull_request_target classified as pull_request | pipeline_source, with merge_request_event classified as pull_request |
| Workflow | workflow path component of workflow_ref, removing repository and ref selector | configuration path component of ci_config_ref_uri, removing project and ref selector |
| Origin | exact issuer, registered provider, run_id and run_attempt when present | exact issuer, registered provider, pipeline_id and job_id when present |

Require origin membership. Use anchored case-sensitive glob matching (* for any sequence and ? for one character); a missing field fails any populated condition. An explicit PR event condition is mandatory for all recognized PR contexts, including when base_ref identifies a PR independently of the displayed event. Ref and workflow parsing must preserve case, subgroup boundaries and ref names containing slashes. Evaluate in order and stop at the first eligible match. Lifetime is 15 minutes through controller maximum (initially 12 hours, configurable through 24 hours), default min(one hour, maximum).

## Remote access and management

- Remote API, build triggers, HTTP CLI and WebSocket CLI accept Basic full account ID plus token or Bearer token. Existing human authentication retains its behavior. Build cause and change records expose account, issuer/provider, repository, branch if present, workflow and run ID.
- Folder **Service Accounts** requires Item/Read for detail, ordered scope, rules, last use, active exchanged-token metadata, latest attempts and tester. Human Item/Configure on owner or administrator permits mutations. Protect mutating forms and live tester submissions using POST, crumb and permission checks. Prevent bypass through folder config.xml, copied/imported folders, User configuration or legacy token endpoints. Show a newly issued static secret only in the issuance response.
- Scope editor lists visible folders, identifies missing rights at every target and offers Item/{Read,Discover,Build,Cancel,Workspace,Configure,Create,Delete}, Run/{Update,Delete,Replay,Artifacts} and Credentials/View when available. No global management, agent or cloud grants.
- Tester accepts a freshly supplied assertion or a stored snapshot with draft rules. Live verification and simulation return labeled verification/evaluation results. Store only bounded diagnostic fields, encode them on display, omit free-form extras, signatures and credentials. Simulating an unverified snapshot never upgrades its verification status. Both modes leave policy and credentials untouched.
- Manage Jenkins » Service Accounts provides administrator inventory and bot import preview/confirm. Manage Jenkins » Security » Workload identity providers edits maximum lifetime, providers and presets for GitHub Actions and GitLab.com or custom enterprise/self-hosted URLs. Provider changes require successful discovery. Existing bindings never expand automatically.
- Expose counts for exchange by registered provider/result (bounded unknown bucket), current active accounts and successful authentication by token kind via the administrator inventory's Stapler remote API. Security listeners receive successful authentication once per transport authentication. Keep tokens and raw headers out of all metrics and audit data.

## Configuration as code

Controller example and fragment for an existing folder's configuration respectively:

```yaml
unclassified:
  workloadIdentityProviders:
    maximumLifetimeMinutes: 720
    providers:
      - name: github
        type: github
        issuer: https://token.actions.githubusercontent.com
```

```yaml
serviceAccounts:
  - name: deployer
    enabled: true
    grants:
      - folder: payments
        permissions: [Item/Read, Item/Build]
    rules:
      - name: release
        origins:
          - provider: github
            repository: finance/payments
        branch: main
        event: push
        lifetimeMinutes: 60
```

Expose the fragment through a folder configuration adapter in the bundled integration, with a JCasC root configurator for importing entries keyed by existing folder full name (`serviceAccountFolders[].folder` and sibling `serviceAccounts`). Load controller providers before dependent folders and run check mode without mutation. Resolve names to stable IDs, preserve IDs for unchanged entries on reload, treat renames without an explicit stable ID as remove/create, and retire removed bindings on commit. Route configuration submissions through the same human authorization and validation service, recording the administrative configuration actor. Exports include policy only.
