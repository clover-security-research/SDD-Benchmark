# Contract: Web UI

| Page | Path | Who |
|---|---|---|
| Rulesets of an organization | `/org/{org}/settings/rulesets`, `/new`, `/{id}` | Owners |
| External checks of an organization | `/org/{org}/settings/external_checks` | Owners |
| Rulesets of a repository | `/{owner}/{repo}/settings/rulesets`, `/new`, `/{id}` | Repository admins. Inherited ones read-only |
| External checks of a repository | `/{owner}/{repo}/settings/external_checks` | Repository admins |
| Applicable rules | `/{owner}/{repo}/rulesets` | Readers, linked from the branches page |
| Rule Insights | `/{owner}/{repo}/rulesets/insights`, `/{id}` | Readers |
| Organization Rule Insights | `/org/{org}/rulesets/insights` | Members, linked from the organization menu |
| Bypass requests | `/{owner}/{repo}/rulesets/bypass-requests`, `/{id}` | Readers. Decision form for reviewers |
| Blocked push | `/{owner}/{repo}/rulesets/blocked/{push_id}` | FR-025. Everyone else gets 404, without a login redirect |

**Ruleset editor**: name, enforcement, target, patterns, rules with their options, bypass list, reviewer teams. It shows notes when:

- Gitea Actions is added: anyone who can merge to a covered branch can change the workflows that bypass it.
- The Admin role is added to an organization ruleset: admins of each targeted repository can bypass it.
- *Require verified signatures* is on and instance signing is not configured: merges that create commits will be rejected.
- A bypass list exists but no reviewer team remains after deletions: new requests cannot be submitted.
- An external check URL is not permitted: ask the instance operator to allow it.

**States and texts**: *Evaluate (set by organization owner)*, *bypassed (request #N)*, *bypassed by Gitea Actions* with workflow and run, *expired*, "Approved — push again within 24 hours" with the covered rules and secrets.

**Pull request merge box**: lists unmet approvals and checks from rulesets, with the ruleset name. Failed external checks show the reason category and response status. The excerpt appears only for check managers, as inert text. Users with write access get a re-run button.

**Implementation**: Go templates with a small TypeScript module for showing rule options. Forms use `form-fetch-action`. New texts go into `options/locale/locale_en-US.json` only.

**Notifications and email**: reviewers get a new request, and requesters get the decision. Both contain masked previews only and link to the request page.
