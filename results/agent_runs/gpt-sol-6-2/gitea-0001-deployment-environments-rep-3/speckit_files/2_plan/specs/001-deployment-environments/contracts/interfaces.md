# Deployment environment interfaces

## 1.28 workflow and operator interfaces

Set `[actions].ENABLE_DEPLOYMENT_ENVIRONMENTS = true` alongside existing Actions settings. Default is false. In the workflow, a concrete job can declare a literal target.

```yaml
jobs:
  release:
    runs-on: ubuntu-latest
    environment: production
    steps:
      - run: ./deploy.sh
```

The job receives authorized target values through existing `secrets` and `vars` contexts at dispatch. Untargeted jobs use existing contexts. An unsupported declaration fails workflow validation. A disabled, missing, deleted, ref-denied or untrusted target produces a visible job failure. Dependencies continue under ordinary Actions semantics.

| Surface | Contract |
|---|---|
| Settings → Environments | Repo admin creates, edits and deletes targets, rules, variables and secret names. Secret changes use replacement and removal forms. Responses contain no saved secret values. |
| Actions run and job view | Show target, hold reasons, quorum and deadline, reviewed workflow and commit, last successful comparison or first deployment message, and distinct terminal outcomes. Use existing repository read access. |
| Individual review | CSRF-protected mutation accepts deployment ID, displayed protection/input revision and approve/reject. Revalidate repository, current write access, reviewer membership and initiator exclusion. A stale or terminal selection cannot change state. A repeated identical vote while pending is idempotent. |
| Environment batch | Accept selected deployment IDs and displayed revisions for approval. Authorize each independently and return per-ID recorded/already recorded, stale, terminal or unavailable result. Avoid disclosing inaccessible deployments. |
| Notifications and retry | Notify eligible reviewers with a link to the exact review. Retry uses existing Actions authorization and shows the new deployment with reuse details where applicable. |
| Audit | Existing authorized audit view/export supports `actions:environment` and correlates configuration, gate and execution events. Integrity check verifies the stream against a protected checkpoint. |

## 1.29 external interfaces

Plan REST under `/api/v1/repos/{owner}/{repo}/environments`. Use existing API authentication and permission middleware and validate access again in shared services.

| Operation | Proposed resource |
|---|---|
| List or create targets | GET/POST collection |
| View, update or delete target and rules | GET/PATCH/DELETE `/{name}` |
| Change scoped values | PUT/DELETE `/{name}/secrets/{key}` and `/{name}/variables/{key}`. Secret listing yields metadata only. |
| List pending or historical deployments | GET `/{name}/deployments?status=...` with standard pagination. Results include deployment ID, commit, environment, effective approvers and result. |
| Submit deployment decision | POST `/{name}/deployments/{id}/decisions` with revision and decision. Return validation error for malformed input, forbidden/unavailable for denied access as appropriate, and conflict for stale or terminal state. |

Organization administrators explicitly grant or revoke repository access. Shared target names and local names cannot collide in authorized repositories. Shared rules apply at review and release and only organization administrators change shared credentials and policy.

External gate requests carry the run, deployment, environment, commit, actor, gate ID, policy revision and expiring request identity. Use instance-approved destinations and existing outbound policy for connection and redirects. Authenticate callback payload and bind it to the request, deployment, gate and policy revision. Consume each valid decision once atomically while pending. A replay, mismatched or expired request, delivery failure or invalid credential grants no authorization. Audit requests and results with redacted metadata.

Emergency release takes one pending deployment ID and a nonempty incident reason from an instance administrator. Recheck target, trust, ref and state. Record actor, reason and bypassed review, timer and external gates. Release follows existing runner claim and dependency rules.
