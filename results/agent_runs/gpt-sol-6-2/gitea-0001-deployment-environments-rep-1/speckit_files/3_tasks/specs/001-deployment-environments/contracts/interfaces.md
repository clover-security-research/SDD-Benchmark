# Workflow and Web Contracts

## Instance and workflow

The proposed configuration is `[actions] ENABLE_DEPLOYMENT_ENVIRONMENTS = false`. Enable it only after provisioning audit verification storage as described in the [research decisions](../research.md).

A job targeting a configured environment can use `environment: production` or the mapping form `environment: {name: production}`. Both use a literal case-insensitive target lookup in the workflow run's repository. A job without a target follows ordinary Actions scheduling. Report a scoped job error for missing or unsupported targets, disabled support, a fork or trust denial, and a disallowed source ref.

At authorized dispatch, existing runner task secret and variable maps receive environment overlays of the same kind. Keep existing masking and repository/fork/reusable-workflow trust enforcement. Job planning, run details, review, notifications and audit must remain free of environment secret values.

## Repository settings and review

| Surface | Behavior |
|---|---|
| Settings → Environments | Repository admins create, update and delete targets and manage rules, variables and write-only secrets. Show secret keys only. History remains visible after deletion to users with the applicable access. |
| Actions run → deployment job | Users with run access see target, commit, immutable workflow revision, diff or first-deployment indication, and outstanding gates. If a historical SHA is unavailable, show that specific comparison failure. Eligible reviewers can approve or reject. |
| Environment pending list | Eligible reviewers select attempts and approve them together. Return a result for every selected attempt, including success, duplicate, stale or closed, and ineligible or unavailable. Recheck each attempt independently. |
| Repository audit log | Existing authorized audit viewers can filter the `actions:environment` family by environment, attempt and commit, inspect attributed decisions and verify exported evidence against the independently retained checkpoint. |
| Environment history | Authorized viewers can see per-environment counts by gate class and outcome, and elapsed gate waiting time per attempt. |

Use session-authenticated, CSRF-protected web mutations under existing repository routing. Post the attempt ID plus the displayed evaluation revision, bind both to the route's repository and job/environment, and recheck authorization server-side. Refresh the displayed state after a conflict. Use a generic unavailable result for out-of-scope IDs. Repeated submissions never add extra votes. Public management and deployment-history APIs are deferred by the spec.
