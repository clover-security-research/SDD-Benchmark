# Contract: User interface

Location: `/org/serviceaccounts/:id`. New parts appear only when the toggle is on and the settings request succeeds.

## Tabs

| Tab | Visible with | Content |
|---|---|---|
| Tokens (default) | As today | Existing token table; never lists workload tokens |
| Trust policies | `serviceaccounts.trustpolicies:read` | List and editor |
| Exchanges | `serviceaccounts.trustpolicies:read` | History |

The tab is part of the URL. Profile and permission sections stay as they are. On externally managed service accounts, *Trust policies* explains that policies are not available. When the org is off, both new tabs show a banner.

## Trust policies

List: name, issuer kind, condition summary, role mapping, enabled switch, edit and delete. The add button is disabled at 20 policies, with the reason. Without write permission everything is read-only.

Editor, by preset ([spec FR-003](../spec.md)):

- Prefills issuer, audience and suggested condition rows. Suggested rows have empty values and must be filled or removed.
- Shows the server's validation error beside the relevant field.

| Situation | Message |
|---|---|
| Audience differs from the instance URL | Warning: tokens requested for the default audience will be refused |
| No conditions, where allowed | Confirmation: everything on this issuer will be accepted |
| No owner pinned on a shared issuer | Error: anyone on the platform could match |
| Role mapping tests `ref` | Guidance: `pull_request_target` runs report the target branch, so also test `event_name` |
| Role mapping is set | Guidance: the role cannot exceed the service account's role, and a lower role excludes individually granted permissions |
| Editing an existing policy | Notice: changes affect only new exchanges; disable the policy to cut off existing tokens |
| Disabling or deleting | Notice: existing tokens stop within 60 seconds, and re-enabling does not restore them |

**Check issuer** shows the result or failure category. For `not_permitted`, it names the operator setting. **Check policy** takes a pasted token, held only in component memory and cleared on close.

## Exchanges

Columns: time, policy, outcome, reason, reference, role. The expanded row shows claims, each check with expected and actual values, and for successes the token ID, expiry and whether the role was limited. Filters: outcome and reference. Each entry offers **Check policy**, which states that signature and expiry are not re-checked.

## Org switch

On the service accounts list page, visible to people with `orgs:write`. Turning it off asks for confirmation and states the effect: exchanges stop now, tokens within 60 seconds, and turning it on again does not restore them.

## General rules

- Claim values are rendered as text, never as HTML or links.
- All text goes through i18n; controls have labels and work by keyboard; status is not shown by colour alone.
- Loading, empty and error states exist for each tab.
