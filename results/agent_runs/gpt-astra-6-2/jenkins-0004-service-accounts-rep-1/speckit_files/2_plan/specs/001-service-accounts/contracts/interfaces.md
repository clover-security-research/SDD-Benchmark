# Controller interfaces

## Workload exchange

POST `/service-accounts/exchange` with Content-Type application/json and body `{"account":"team-payments/deployer","id_token":"<provider assertion>"}`. This exact route accepts sessionless, crumb-free requests. Limit body size, parse strictly, suppress request-body logging, and set Cache-Control: no-store. Other state-changing browser actions require the normal CSRF protection.

| Result | HTTP and JSON |
|---|---|
| Issued or reused | 200 with token (opaque string), expires_at (UTC RFC 3339), account and rule (current display names) |
| Verified, enabled account with no eligible rule | 403 with `{"error":"no matching rule"}` |
| Invalid or untrusted identity, missing or unavailable account | 403 with generic access-denied error. Record detailed reasons only in authorized diagnostics. |
| Invalid JSON/fields, media type, method | 400, 415, 405 respectively |
| Transient persistence failure | 503, no issued credential in response |

Select a provider only by exact configured issuer. Verify signature using that provider’s keys, expiration, optional not-before, and aud equal to the configured controller root URL (string or singleton audience containing the exact URL). Reject malformed or ambiguous claims. Refresh on an unknown key once. Apply the following transformations only after verification.

| Field | GitHub Actions | GitLab CI |
|---|---|---|
| Repository | repository | project_path |
| Branch | base_ref if present in PR context, otherwise strip refs/heads/ from a branch ref | ref only with branch ref type |
| Event | event_name, pull_request and pull_request_target become pull_request | pipeline_source, merge_request_event becomes pull_request |
| Workflow | workflow path parsed from workflow_ref | config path parsed from ci_config_ref_uri |
| Environment / run | environment / run_id | environment / pipeline_id plus job_id when available |

Retain diagnostic original spellings. Reject malformed paths for populated conditions. Tags have no branch. First filter by exact trusted issuer/repository association, then evaluate each rule in saved order. Match nonempty fields case-sensitively across the whole value (literal text, anchored glob with * and ?). Missing claims fail populated matchers. PR context requires literal pull_request. Rule limits apply to each exchange independently.

## Credential and UI contracts

| Surface | Access and behavior |
|---|---|
| Remote API, build endpoints, CLI -http and -webSocket | Static token via Basic exact account ID or Bearer. Exchanged token via Bearer only. Distinguish token types by reserved prefix. Re-evaluate validity and object rights on every operation, including after transport setup. Successful credential authentication fires SecurityListener.fireAuthenticated2 once and increments type counter. |
| Folder » Service accounts | Item/Read sees accounts, last used or never, scope, ordered rules, provider spellings, active credential metadata/expiries and history. Owner Configure or Overall/Administer manages accounts, named static tokens and rules. Show newly minted static secret once. Add-folder chooser lists visible folders only. Failed delegation returns all missing rights by folder with no partial save. |
| Account tester | Read access. POST live identity verifies through exchange evaluator. POST history ID plus draft conditions simulates against saved snapshots, shows original verification status/time and labels simulation. Unverified inputs cannot yield a verified match. Show first predicted rule or mismatches per rule. Neither mode issues a credential or saves changes. |
| Manage Jenkins » Security » Workload identity providers | Overall/Administer edits providers, refresh status and controller maximum. Offer GitHub Actions and GitLab CI presets from the specification plus enterprise issuer input. |
| Manage Jenkins » Service Accounts » Import from user | Overall/Administer sees inventory, selects bot and destination, previews enabled delegable rights there by checking the source authentication, then confirms creation under a distinct ID. Recheck both principals’ rights and collisions on commit. Leave source credentials/access intact. |
| Observability | Count exchanges by registered provider (unknown bucket) and result, active accounts as a gauge, authentications by type. Log failed exchanges at FINE and owner changes at INFO with actor/action/time. Exclude token values and arbitrary claim payloads from exports, logs, metrics and tester history. |

## Configuration as code

Proposed JCasC shape (the owning folder exists before application):

```yaml
unclassified:
  workloadIdentityProviders:
    maximumMinutes: 720
    providers:
      - name: GitHub
        issuer: https://token.actions.githubusercontent.com
        mapping: GITHUB_ACTIONS
    serviceAccounts:
      - folder: team-payments
        name: deployer
        enabled: true
        grants:
          - folder: team-payments
            permissions: [Item/Read, Item/Build]
        rules:
          - name: main
            repository: acme/payments
            mirrors:
              - issuer: https://token.actions.githubusercontent.com
                repository: acme/payments
            branch: main
            minutes: 60
```

Accept optional environment/event/workflow and limit grant lists on each rule. Resolve permission display keys to installed permission IDs. Match existing definitions by owner/name and rule name on reload, preserve stable IDs for unchanged records, validate complete candidates before publishing. Explicitly deleting and recreating an identity allocates a new ID. Keep issued credentials, diagnostic history and internal UUIDs outside YAML export.
