# Management and Rule Contract

| Surface | Access | Behavior |
|---|---|---|
| Folder Service Accounts | Item/Read on owning folder or administrator | Lists account ID, enabled state, last use, grants, rule order and last 200 exchange attempts per account. Shows verification stage or verified claims and per-rule mismatch reasons. |
| Account management | Item/Configure on owning folder or administrator | Create, edit, delete, disable and re-enable. Saves report missing permissions by folder. Issue named static tokens with expiry and show secret once. Revoke by token ID and show activity. |
| Test rule | Item/Read on owning folder or administrator | POST a fresh provider identity using the authenticated UI with a crumb. Returns sanitized verification and matching diagnostics, using the same evaluator as exchange. |
| Manage Jenkins | Overall/Administer | Configure issuer type, name, URL, presets and lifetime cap. List all accounts, token activity and aggregate metrics. Import by existing User ID and selected folder, reviewing scope before saving a distinct new account ID. |

State mutations use POST and server-side validation. Token material and verifiers are excluded from account views, history, build causes, logs and exports. Record supported permission IDs as Jenkins defines them. Grant sets cover the scoped Item, Run and Credentials permissions enumerated in the spec.

## Rule fields

The provider adapters produce repository, branch, environment, event, workflow and run ID. GitHub uses `repository`, `base_ref` or a heads-classified `ref`, `environment`, `event_name`, repository-relative path from `workflow_ref`, and `run_id`. GitLab uses `project_path`, `ref` when `ref_type` is branch and the pipeline is branch-classified, `environment`, `pipeline_source`, path from `ci_config_ref_uri`, and `pipeline_id`. Missing and null claims stay absent. Preserve subgroup segments. Strip known provider wrapper syntax and ref suffixes. Normalize GitHub `pull_request` and `pull_request_target` and GitLab `merge_request_event` to `pull_request`. Require that exact event condition for PR-classified claims.

Match whole values case-sensitively. Support literal text and bounded glob patterns with `*` matching any sequence and `?` matching one character, including path separators. Require repository and AND every supplied condition. Evaluate rules in displayed order and use the first eligible match. An omitted scope limit inherits account scope at issuance. The editor previews provider repository naming and exposes missing-claim results through the tester.

## Configuration as Code and metrics

Use proposed global symbol `workloadIdentity` for provider definitions and maximum lifetime and `folderServiceAccounts` for account definitions keyed by owning folder full name and short name. Definitions include enabled status, ordered grants and trust rules. Apply through the same validation as UI writes. Repeated equivalent apply retains account and rule identities. Runtime tokens, history and usage are excluded from declarative export.

Expose exchange counter by registered provider and outcome (with an unknown-provider bucket), active account gauge, and authentication counter by static/exchanged type in the administrator view and installed Metrics registry where available. Exclude account IDs and input claim values from metric dimensions.
