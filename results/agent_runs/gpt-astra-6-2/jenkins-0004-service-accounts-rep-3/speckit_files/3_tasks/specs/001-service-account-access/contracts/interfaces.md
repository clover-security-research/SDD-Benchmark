# Controller interfaces

## Exchange and authentication

`POST /service-accounts/exchange` accepts application/json with required string fields `account` and `id_token`. This exact route is sessionless and crumb-free. Bound request size, reject invalid field types and never echo the input. Treat the unverified issuer only as a registry lookup key. Require an enabled account, verified signature, exact registered issuer, unexpired exp, satisfied nbf when present and aud containing the configured Jenkins root URL. Check every retry before reuse.

| Result | HTTP response |
|---|---|
| Success | 200 JSON with token (opaque bearer), expires_at (UTC RFC 3339), account (full ID) and rule (matched name). Set Cache-Control: no-store. |
| Invalid request | 400 for malformed JSON or missing fields, 405 for other methods, 415 for unsupported media. |
| Authentication failure | 401 for unverifiable identity, unusable account or expired assertion. Keep detailed verification diagnostics in authorized history. |
| Verified, no eligible rule | 403 JSON with error equal to “no matching rule”. |
| Persistence unavailable | 503 without disclosing a credential. |

Use first eligible matching rule in list order. Whole-string, case-sensitive glob matching supports literal text, * (zero or more characters) and ? (one character), including slash within a path. Missing values fail nonempty conditions. Provider selection is an explicit set of IDs on each rule. Show native repository spelling for every selected provider.

| Input | GitHub Actions | GitLab CI |
|---|---|---|
| Repository | repository | project_path, preserve all subgroups |
| Branch | base_ref for review, otherwise strip refs/heads/ only | ref only for branch ref_type |
| Environment | environment | environment |
| Event | event_name, pull_request and pull_request_target → pull_request | pipeline_source, merge_request_event → pull_request |
| Workflow | workflow path from workflow_ref, stripping repository and revision | configuration path from ci_config_ref_uri, stripping project and revision |
| Run provenance | run_id, run_attempt when present | pipeline_id, job_id when present |

Classify event/ref before evaluating branch patterns. Require literal Event = pull_request for all review traffic. A wildcard or omitted event cannot opt in. Prevent unknown, contradictory or ambiguous event/ref data from selecting a branch deployment. Treat tags as tags even when named main. Missing workflow paths remain absent.

A rule lifetime is 15 minutes through the controller maximum inclusive. Default is the smaller of one hour and that maximum. The admin maximum defaults to 12 hours and ranges from 15 minutes to 24 hours. Validate configured lifetimes on save and cap new issuance at the current maximum. Reuse only a still-live equivalent token with at least ten minutes left. Otherwise issue another live token. Bearer works for static and exchanged credentials on remote APIs, job triggers and both CLI transports. Basic accepts account ID plus static secret. Invalid service credentials fail closed.

## Folder and administrator surfaces

| Surface | Authorization and behavior |
|---|---|
| Folder → Service accounts | Item/Read lists IDs, last use, scope, ordered rules, active credential metadata, attempts and changes. The add-folder selector returns visible folders. Reader may POST a live token to test or replay safe recorded verified claims against current or draft rules. Show original verification time and expiry on replay. Use the exchange evaluator without issuing, refreshing credentials or saving a rule. |
| Folder mutations | Owner Item/Configure or Overall/Administer, POST and ordinary Jenkins CSRF protections. Validate all delegation targets. Return field errors listing target and missing rights and retain the old revision on any failure. Expose a static secret once on successful issue. |
| Manage Jenkins → Service Accounts | Overall/Administer inventory with owner, state and last use. Two-step import previews a source user's local permissions and confirms a distinct new account. Never import secrets. |
| Manage Jenkins → Security → Workload identity providers | Overall/Administer. Offer GitHub Actions and GitLab CI presets, enterprise/self-hosted issuer URLs and maximum lifetime. Presets require explicit registration. |
| Observability | Show safe typed claim values only from the diagnostic allowlist in the mapping above, with length limits and output escaping. Suppress arbitrary custom claims, tokens and headers. Fire SecurityListener.fireAuthenticated2 once per successful authentication. Log exchange failure classifications at FINE and actor/action/time for owner mutations at INFO. |

## Configuration as Code

Use data-bound descriptors for the following shape. An existing folder is addressed by full name. Each declared folder owns its serviceAccounts list. Treat omission of a folder as unmanaged, an explicit empty account list as removal of its managed accounts, and identical reapplication as a no-op. Resolve stable identities before applying ordered rules and grants. Retain issued credentials across unchanged reloads. Export configuration and omit operational history, tokens and hashes.

```yaml
unclassified:
  workloadIdentityProviders:
    maximumLifetimeMinutes: 720
    providers:
      - name: github
        issuer: https://token.actions.githubusercontent.com
        mapping: githubActions
  serviceAccountFolders:
    folders:
      - folder: payments
        serviceAccounts:
          - name: deployer
            enabled: true
            grants:
              - folder: payments
                permissions: [hudson.model.Item.Read, hudson.model.Item.Build]
            rules:
              - name: release
                providers: [github]
                repository: kestrel/ledger
                branch: main
                lifetimeMinutes: 60
```

Resolve references after folders and providers are available, stage the complete candidate configuration and validate it before publishing. Preserve the preceding configuration if discovery, collision checks or delegation fail. Administrative CasC reload records the initiating actor or SYSTEM. Require unique provider display references in YAML and unique rule names per account for unambiguous reconciliation.
