# Contract: Claims and Rule Matching

## Normalization

A value that is absent, not a string, or empty is *missing*. `run_id` and `pipeline_id` may also be integers.

| Normalized | GitHub Actions | GitLab CI |
|---|---|---|
| Repository | `repository` | `project_path` |
| Branch | Pull-request run: `base_ref`. Otherwise `ref` without `refs/heads/`, only if it has that prefix | `ref`, only if `ref_type` is `branch`, `ref_path` is `refs/heads/<ref>` and it is not a pull-request run |
| Environment | `environment` | `environment` |
| Event | `event_name` | `pipeline_source`; `merge_request_event` becomes `pull_request` |
| Workflow | `workflow_ref` without the `<repository>/` prefix and the last `@refs/…`; missing if the prefix differs | `ci_config_ref_uri`: path after `<project_path>//`, without the last `@refs/…`; missing if the project differs |
| Run id | `run_id` | `pipeline_id` |

## Pull-request runs

Any one signal is enough.

| GitHub Actions | GitLab CI |
|---|---|
| `event_name` starts with `pull_request` | `pipeline_source` is `merge_request_event` or `external_pull_request_event` |
| `base_ref` or `head_ref` non-empty | `pipeline_source` is `parent_pipeline` or `pipeline` |
| `ref` starts with `refs/pull/` | `ref` or `ref_path` starts with `refs/merge-requests/` |
| `ref` is neither `refs/heads/…` nor `refs/tags/…` | `job_project_path` or `source_project_path` present and different from `project_path` |
| | `ref_type` is not `branch` or `tag`, or disagrees with `ref_path` |

GitLab reports a merge request's source branch as an ordinary branch ref, so a plain-looking `ref_path` does **not** clear a pipeline started by another one ([research R11](../research.md#r11-pull-request-detection)).

**Pull-request event names** a rule can select: `pull_request`, `pull_request_target`, `pull_request_review`, `pull_request_review_comment`, `external_pull_request_event`.

## Patterns

| Token | Matches |
|---|---|
| `*` | Zero or more characters except `/` |
| `**` | Zero or more characters including `/` |
| anything else | Itself, case-sensitively |

There is no escaping. The whole value must match. A pattern has at most 512 characters and 10 wildcards. The first segment of Repository has no wildcard and is followed by `/`.

## Matching a rule

1. The run's provider is selected in the rule.
2. For a pull-request run, the rule's Event is, without wildcards, one of the event names above and equals the run's event.
3. Each set condition has a present, matching value.

## Required test cases

| Run | Rule | Result |
|---|---|---|
| GitHub `push` to `main` | branch `main` | Match |
| GitHub `pull_request`, base `main` | branch `main` | No: pull request |
| GitHub `pull_request`, base `main` | branch `main`, event `pull_request` | Match |
| GitHub `pull_request_target` | event `pull_request` | No: different event |
| any pull-request run | event `*`, `pull_*` or `**` | No: pull request |
| GitHub `push` of tag `v1` | branch `*` | No: branch missing |
| GitLab merge request, source branch `main` | branch `main` | No: pull request |
| GitLab merge request | event `pull_request`, no branch | Match |
| GitLab merge request | event `pull_request`, branch `main` | No: branch missing |
| GitLab `parent_pipeline`, `ref_path` `refs/heads/main` | branch `main` | No: pull request |
| GitLab `parent_pipeline` | event `parent_pipeline` | No: not a pull-request event name |
| `acme/api-x` | repository `acme/api` | No |
| `acme/a/b` | repository `acme/*` | No; `acme/**` matches |
| `Acme/api` | repository `acme/api` | No |
