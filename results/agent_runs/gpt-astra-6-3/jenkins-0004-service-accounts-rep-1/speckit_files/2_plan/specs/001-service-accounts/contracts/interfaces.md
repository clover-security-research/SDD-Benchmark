# Proposed Jenkins interfaces

## Remote access

POST `/service-account-exchange` with application/json and fields `account` (full ID) and `idToken` (platform JWT). Expose an UnprotectedRootAction and exact method/path CrumbExclusion only here for this feature. Ignore browser identity. Reject query credentials, malformed or oversized bodies (400). Use no-store responses and redact request bodies, headers, exception details and token fields from diagnostics.

- 200 returns JSON with `token`, `expiresAt` (UTC ISO 8601), `account` and `rule`. No cookie or refresh token.
- 401 generic invalid exchange for unknown, disabled or unverifiable submissions. 403 with `{"error":"no matching rule"}` for verified unmatched evidence on an active account. Fail closed with generic 503 for unavailable durable storage.
- Use Bearer for either Jenkins credential or Basic with full account ID and static secret. Reserve versioned prefixes `jsa_s1_` and `jsa_e1_`. Reject exchanged Basic credentials. Apply existing Jenkins transport and crumb rules elsewhere. Invalid credentials yield 401, forbidden operations 403 or existing concealed 404. CLI uses the same headers at handshake and reports denial through command status after connection.

## Verification and matching

Require exact registered issuer, verified signature, required unexpired exp, valid nbf and iat when present, exact single audience equal to configured root URL, repository, event and run ID. Reject absent root URL. Verify every retry. Use these case-sensitive mappings.

| Field | GitHub Actions / Enterprise Server | GitLab.com / self-hosted |
|---|---|---|
| Repository | repository | project_path including subgroups |
| Branch | nonempty base_ref for review, otherwise strip refs/heads/ from branch ref | ref only for branch ref_type |
| Event | event_name | pipeline_source |
| Environment | environment | environment |
| Workflow | path in workflow_ref after repository and before @ref | path in ci_config_ref_uri without host, project or @ref |
| Run | run_id | pipeline_id |

Reject conflicting event and review indicators. Tags have no branch. Normalize pull_request_target, pull_request and merge_request_event to pull_request. Require literal pull_request for review eligibility. Match selected issuer's repository and all populated conditions against whole strings. Blank optional conditions are ignored, missing required values fail. Only * and ? are wildcards, matching zero or more and exactly one non-slash characters respectively. Use bounded matching. Stop at first eligible match and mark later rules skipped.

## Management surfaces

- Folder `service-accounts/` tab and direct routes require Item/Read for details, last use, grants, rules, active token metadata, history and tester. Human Item/Configure on owner permits lifecycle, rule ordering and token changes. Administer permits management across folders. Deny service actors every management mutation. Use POST and Jenkins crumb protection for writes and tester, check rights server-side, escape displayed claims and return stale revision conflicts as 409.
- Add folder lists visible folders. Save returns grouped missing permissions by folder with no partial update. Show expected repository spelling per provider. Return new static value in one no-store creation response. Tester accepts fresh ID token or verified attempt ID and optional draft conditions. Return normalized evidence, match and reasons. Label historical mode as unable to verify current validity. Neither mode saves, issues nor changes usage.
- Manage Jenkins exposes administrator inventory, metrics and Import from user. Preview effective allowlisted folder rights for a selected user, exclude global grants and ambiguous provenance, revalidate on confirmation and leave source unchanged. For strategies lacking grant provenance require independently evidenced folder grants or show an empty proposal. Security → Workload identity providers manages providers and lifetime cap. Hosted issuers are fixed to https://token.actions.githubusercontent.com and https://gitlab.com.

## Configuration as Code

Proposed GlobalConfiguration symbol under `unclassified`. Example assumes existing folders and configured root URL.

```yaml
unclassified:
  serviceAccounts:
    maximumMinutes: 720
    providers:
      - name: Actions
        type: GITHUB_ACTIONS
        issuer: https://token.actions.githubusercontent.com
    folders:
      - owner: team-payments
        accounts:
          - name: deployer
            enabled: true
            grants:
              - folder: team-payments
                permissions: [Item/Read, Item/Build]
            rules:
              - name: main-release
                mirrors:
                  - issuer: https://token.actions.githubusercontent.com
                    repository: kestrel/ledger
                branch: main
                event: push
                minutes: 60
```

Other types are GITHUB_ENTERPRISE_SERVER, GITLAB_COM and GITLAB_SELF_MANAGED. Optional rule fields include environment, workflow and limitTo (grant list). Resolve display permission names to canonical IDs. Validate the full submitted configuration with the same services under trusted administrator context. Upsert by issuer, bound owner plus name and rule name. Preserve unchanged IDs and revisions on repeat apply. Leave omitted accounts untouched, replace explicitly supplied ordered lists, reject unresolved references atomically. Exclude credentials and runtime evidence from binding and export.
