# Proposed JSON API

Authenticated base `/api/alerting/response-actions`. Resolve active organization from Grafana context. Require normal write protections. Check both feature controls. Return 400 for invalid fields, 401 for login, 403 for denied operations, 404 for missing or invisible resources and 409 for stale revisions or closed requests. Return safe field errors without rendered secrets.

| Method and relative path | Request and response |
| --- | --- |
| GET /actions, GET /actions/{uid} | List or inspect sanitized definitions and secure field presence |
| POST /actions, PUT /actions/{uid}, DELETE /actions/{uid} | Create (201), replace with expected revision (200), delete with revision (204) |
| POST /actions/{uid}/test | confirmed real operation, sample context or authorized recent rule/instance reference, inputs, requestId → 202 run |
| POST /runs | ruleUid, instance identity, actionUid, inputs, requestId → 202 run after resolving current manual binding |
| GET /runs, GET /runs/{uid}, GET /runs/{uid}/export | Authorized cursor page, detail or sanitized export. Filter by ruleUid, instance, actionUid and state before pagination |
| GET /runs/{uid}/proposal, POST /runs/{uid}/decisions | Approver-only sanitized target and inputs, then approve or reject → current state and count. Server resolves channel from offer |
| GET /settings, PUT /settings | Organization Admin reads or sets buttonsEnabled |

Expose equivalent action CRUD under `/api/v1/provisioning/response-actions` using the same service, provenance conventions and write-only secure updates. Terraform uses UID as resource ID and preserves unchanged protected state. Use this optional rule array in Ruler grafana_alert, provisioning rules, file rules and resource spec with native field casing.

```json
{"responseActions":[{"actionUid":"restart","mode":"automatic","inputs":{"host":"{{ .Labels.host }}"},"onResolve":true}]}
```

## Validation and execution

- Require name, kind, operation, unique input names, type (string, number or boolean), compatible defaults and required flag. Reject unknown inputs. Apply defaults, render bindings against instance context, validate types and required values, then render operation with Inputs. Compile notification templates at save. Fail missing values before sending. Support Labels, Annotations, Values, RuleUID, RuleTitle, Inputs and ExternalURL.
- HTTP takes method, URL, headers, body, accepted status codes/ranges (default 200–299) and timeout seconds (default 10, greater than zero through 60). Reject malformed methods, headers and unsupported schemes. Validate rendered destination and every redirect through notification connection policy including allowed internal services. Check secure origins on every hop and refuse unauthorized forwarding. Use final status within one attempt timeout.
- Each header has name, secure and write-only value when secure. Return configured status only. Omission preserves existing value, explicit clear removes it. Prevent reclassification from exposing prior values. Restrict secure origins to concrete approved scheme, host and port. Require secret replacement when expanding authority. Render first and inject credentials last.
- Grafana variants take silence matchers/duration/comment, annotation text/tags, pause target rule UID or API method/relative path/templated body. Resolve all targets within organization and execute as its dedicated identity. No implicit unpause.
- Approvals default to zero, otherwise require 1–3 and configured Slack or Teams destinations. Apply to all origins. Never count requester. Return 200 with “Already approved by you” on repeat approval including after quorum.
- Return [run fields](../data-model.md) with attempts containing method, final URL, sent headers/body, response status, headers and first 4096 body bytes plus truncation flag. Mask protected fields and reflected values before truncation, persistence, logging or display. Withhold unsafe encodings and ambiguous echoes. Escape displayed content and shell-quote Copy as curl with explicit protected placeholders.

## Authorization

Reader grants library read to Viewer, Editor and Admin by default. Writer grants write and test to Editor and Admin. Approver defaults to Admin. Register independent fixed roles assignable to users and teams. Rule edit allows attachment selection. Require rule visibility plus edit authority or organization Admin for manual execution. Recheck live instance, binding and inputs at confirmation. Recent tests require rule visibility. Only test author and org Admin see sample history. Approval grants minimal review and decision access only. Apply current rule read or recorded folder read after deletion to timeline, list, detail, export and curl. Never expose hidden totals.
