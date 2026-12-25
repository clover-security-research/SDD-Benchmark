# REST API Contract (`/api/v1`)

Documented in swagger via `make generate-swagger`. JSON bodies; standard Gitea pagination (`page`, `limit`) and error shape. All endpoints return 404 when `[ruleset] ENABLED = false`.

## Rulesets
| Method and path | Who | Notes |
|---|---|---|
| `GET /orgs/{org}/rulesets` | org member | list |
| `POST /orgs/{org}/rulesets` | org owner | 201; enforcement defaults to `evaluate`; 422 on invalid pattern, 403 at the max count |
| `GET/PATCH/DELETE /orgs/{org}/rulesets/{id}` | read: org member; write: org owner | |
| `GET /repos/{owner}/{repo}/rulesets` | read access | own and inherited, `inherited:bool`, effective enforcement, `set_by_repository` flag |
| `POST /repos/{owner}/{repo}/rulesets` | repo admin | repo ruleset |
| `GET/PATCH/DELETE /repos/{owner}/{repo}/rulesets/{id}` | read: read access; write: repo admin | inherited ones: write refused (403) |
| `PUT /repos/{owner}/{repo}/rulesets/{id}/evaluate-override` | repo admin | only if `allow_repo_evaluate`, else 403 |
| `DELETE /repos/{owner}/{repo}/rulesets/{id}/evaluate-override` | repo admin or org owner | reset |

Ruleset object: `id, name, owner, repository (nullable), enforcement, allow_repo_evaluate, targets{repo_include, repo_exclude, ref_include, ref_exclude}, rules{…}, bypass_actors[{type,id}], bypass_reviewer_teams[id], created, updated`.

## Insights
| `GET /repos/{owner}/{repo}/rulesets/insights` | read access | filters `ruleset`, `actor`, `outcome`, `branch`, `since`, `before` |
| `GET /orgs/{org}/rulesets/insights` | org member | same filters plus `repo`; only readable repositories |

Evaluation object: `id, time, repository, actor, ref, old_commit, new_commit, ruleset{id,name}, outcome, bypass{kind,request_id}, rules[{rule,ok,message,commit,check}], findings[{type,path,line,commit,preview}], signatures[{commit,author,committer,key_owner}]`. Never contains secret values.

## Bypass requests
| `GET /repos/{owner}/{repo}/rulesets/bypass-requests` | read access | status filter |
| `POST /repos/{owner}/{repo}/rulesets/{id}/bypass-requests` | pusher | body `{branch, reason}`; 403 unless a rejection by this ruleset for this user and branch exists and the ruleset has reviewers |
| `POST /repos/{owner}/{repo}/rulesets/bypass-requests/{n}/approve` / `deny` | reviewer team member, not requester | body `{comment}`; 409 if already decided or expired |

## External checks
| `GET /repos/{owner}/{repo}/rulesets/external-checks` | repo admin | secret never returned |
| `POST …/external-checks` | repo admin | `{name,url,secret}` |
| `DELETE …/external-checks/{id}` | repo admin | |
| `POST …/external-checks/{id}/test` | repo admin | returns `{status, body}` with at most 4 KB |

## Web pages
Org settings Rulesets (list, edit), repository settings Rulesets, external checks, repository Insights tab, organization Insights, and `/{owner}/{repo}/blocked-push/{token}` (pusher and site admins only; 404 for others).
