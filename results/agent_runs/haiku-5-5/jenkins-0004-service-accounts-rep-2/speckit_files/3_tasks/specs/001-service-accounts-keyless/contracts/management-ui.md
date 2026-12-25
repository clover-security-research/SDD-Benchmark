# Contract: Service accounts management surface

**Covers**: FR-001 to FR-006, FR-009, FR-011 to FR-019, FR-035 to FR-037, FR-040, FR-041. **Stories**: US1, US2, US4, US5, US7, US9.

Paths are shown relative to the owning group (for example `/job/team-payments/serviceAccounts/`). Stapler actions are named in the code; the URLs below are the contract.

## Permission matrix

| Surface | Read (Item/Read on the group) | Write (Item/Configure on the group) |
|---|---|---|
| Service accounts tab (list) | yes | no |
| Account page | yes | no |
| Exchange history | yes | no |
| Rule tester | yes | no (it never issues a token) |
| Create account, edit scope, enable/disable, delete | no | yes |
| Create or revoke static token | no | yes |
| Add, edit, delete, reorder trust rules | no | yes |
| Import from user | no | yes |
| Controller-level identity providers and maximum lifetime | Jenkins administrator only | Jenkins administrator only |

Administrators can do every write in every group. Write handlers check permission on the server. Hidden controls are not the control (research D17).

## Service accounts tab

- **Action**: `TransientActionFactory` contribution for groups (research D1). Visible when the group is visible and the feature flag is on.
- **List**: account id, enabled state, number of rules, number of static tokens (active / total), and last-used time for each token row when the account is opened.
- **Empty state**: explains creating the first account and links to the create form.
- **Folder members** (Item/Read only): see the list and pages, with no edit controls. Their write requests get a `403` from the server.

## Create account

- **Form fields**: `name` (required, unique in group), `scope` (first grant is the group, fixed).
- **Submit**: `POST` to the create action. Returns the account page.
- **Errors**: duplicate name; invalid name; missing permissions (FR-005).

## Scope editor (FR-003 to FR-005)

- Grants are shown as rows: folder, then permission checkboxes.
- **Add folder** opens a picker listing every group the saving user can see. The picker lists only readable groups (FR-003).
- **Permission choices**: exactly the FR-004 list. `Credentials/View` appears only when the Credentials plugin is present (research D17).
- **Save**: for every grant, the server checks each permission on that grant's folder. On failure, the response lists every missing pair as `folder: permission`, and nothing is saved (FR-005, US5-1).

## Static tokens (FR-009)

- **Create**: name, expiry (1 to 90 days; default 30). On success, show the plain value once with a copy control. Reloading the page never shows it again.
- **List**: name, expiry date, last-used time (first release: last used only, no sparkline, per spec assumption), state (active, expired, revoked).
- **Revoke**: immediate; the row stays with state revoked.

## Trust rules (FR-014 to FR-019)

- **Editor fields**: name; Repository (required; shows, beside the field, how that repository is written on each registered provider, FR-015); Branch; Environment; Event; Workflow; Limit to (optional, a subset of the account's scope, using the same editor as the scope); lifetime (15 min to controller maximum; default 1 h).
- **Order**: list order is evaluation order; drag or move-up/move-down controls persist the new order (FR-019).
- **Limit to validation**: a Limit to that exceeds the account's scope fails on save and lists the missing pairs (FR-017).
- **Warning**: a rule whose Limit to names a folder that no longer exists shows a warning on the account page (edge case).

## Enable, disable, delete

- **Disable**: a confirmation page states that all tokens stop working at once. Records `disabledAt`.
- **Re-enable**: restores new exchanges and static tokens. Tells the user that exchanged tokens issued before the disable stay refused.
- **Delete**: confirmation lists the number of static tokens and rules that will stop working.

## Account page

Sections: summary (id, owner, enabled state, created by and at), scope, trust rules, static tokens, exchange history (last 200), audit history (with editor and time for every change, FR-038).

## Exchange history (FR-032, FR-033)

- **Table**: time, provider, result (issued / refused), matched rule or per-rule reasons, normalized claims, raw claims (expandable).
- **Never shown**: the identity token. The page has no field for it.

## Rule tester (FR-034)

- **Input A**: an identity token (pasted). Verified the same way as an exchange (contract `token-exchange.md`, same reason codes), then the rule evaluation runs. Shows the matching rule, or the reasons per rule. Issues no token.
- **Input B**: a recorded history entry (select one). Evaluates the current rules against the recorded normalized claims. The result is labelled "not signature-checked".
- **Output**: the rule that would match (name), or per-rule reasons, and for PR events the PR-isolation explanation.

## Import from user (FR-041, US9)

- **Input**: an existing user (picker) and the target group.
- **Proposal**: a scope built from the user's current permissions in the target group, shown editable before save. The original user is never modified.
- **Save**: the normal create path with the same permission checks (FR-005).

## Controller-level identity providers (FR-011 to FR-013)

- **Location**: the controller's global configuration page, administrator only.
- **Fields**: display name, type (GitHub Actions or GitLab CI), issuer URL. Presets fill issuer for GitHub Actions and GitLab.com; self-hosted GitLab and GitHub Enterprise Server are typed in.
- **Save**: fetches the signing keys (research D10). A duplicate issuer fails on save.
- **Maximum lifetime**: 15 min to 24 h; default 12 h. Lowering it caps new exchanges only (edge case).

## Declarative configuration (FR-040)

- Providers, accounts, scopes, and rules bind through `@DataBoundConstructor` and `@DataBoundSetter`, with `Descriptor`s (research D20). No UI change is needed for this.

## Messages and accessibility

- All strings go in `Messages.properties` next to the Jelly views, following the existing `core/src/main/resources` pattern.
- Every control has a label. Error summaries list missing permissions as text, not only colour.
