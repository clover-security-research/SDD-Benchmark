# Contract: Claims and Trust-Rule Matching

Requirements: FR-029 to FR-036. This is the reference for unit-test tables.

## Normalization

Only JSON strings and integers are used; other types and empty strings count as absent.

| Value | GitHub Actions | GitLab CI |
|---|---|---|
| Repository | `repository` | `project_path` |
| Repository identifier | `repository_id` | `project_id` |
| Branch | `base_ref` if set; else `ref` without `refs/heads/`, only if it starts with that | `ref` if `ref_type` is `branch` and the run is not a merge-request run |
| Environment | `environment` | `environment` |
| Event | `event_name` | `pipeline_source`; `merge_request_event` becomes `pull_request` |
| Workflow | `workflow_ref`, minus the leading `<repository>/` and everything from the **last** `@refs/` | `ci_config_ref_uri`, the part after `//`, minus everything from the last `@refs/` |
| Run id, attempt, job | `run_id`, `run_attempt`, `check_run_id` | `pipeline_id`, none, `job_id` |

Cutting at the last `@refs/` means an odd file name can only lengthen the result, never imitate another workflow.

## Pull-request runs

A run is a pull-request run if any of these hold:

| GitHub Actions | GitLab CI |
|---|---|
| `event_name` starts with `pull_request` | `pipeline_source` is `merge_request_event` or `external_pull_request_event` |
| `base_ref` or `head_ref` present | `ref` or `ref_path` starts with `refs/merge-requests/` |
| `ref` starts with `refs/pull/` | |

**Events that must be named** even when nothing marks the run as a pull request: `issue_comment`, `workflow_run`, `merge_group` (GitHub); `parent_pipeline`, `pipeline` (GitLab).

For both groups, the Event condition must be present, contain no `*`, and equal the run's Event. An empty condition, `*` or `pull_request*` does not match.

## Patterns

- `*` matches any characters except `/`. `**` matches any characters including `/`. All other characters are literal; there is no escape or `?`.
- The whole value must match. Matching runs in linear or bounded time (no regular expressions built from user input).
- Repository ignores letter case (root locale). Other values are case-sensitive.
- The first segment of Repository must contain no `*`, and there must be at least two segments.
- Patterns are at most 500 characters.

## Evaluation of one rule

Checked in this order; the first failure is the reported reason, and the tester also lists all other failing conditions.

| Reason code | Meaning |
|---|---|
| `PROVIDER_NOT_SELECTED` | The rule does not include this provider |
| `REPOSITORY_MISMATCH` | |
| `REPOSITORY_ID_MISMATCH` | A pin exists for this provider and differs, or the claim is absent |
| `PULL_REQUEST_NOT_NAMED` | Pull-request run; Event does not name it |
| `EVENT_NOT_NAMED` | Event from the "must be named" list |
| `EVENT_MISMATCH`, `BRANCH_MISMATCH`, `ENVIRONMENT_MISMATCH`, `WORKFLOW_MISMATCH` | Condition set; value absent or different |
| `EMPTY_SCOPE` | Conditions match, but the effective scope is empty. The exchange is refused; later rules are not tried |
| `MATCHED` | |

The first rule whose conditions match is used.
