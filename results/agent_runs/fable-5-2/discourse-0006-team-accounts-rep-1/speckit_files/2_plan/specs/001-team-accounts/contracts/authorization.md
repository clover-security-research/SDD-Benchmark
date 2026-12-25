# Contract: Authorization

**Feature**: `001-team-accounts` | **Date**: 2026-12-23

This is the contract the Guardian extension (`lib/guardian/team_account_guardian.rb`) and the policy objects under `app/services/team_accounts/` must satisfy. Each rule is evaluated on the server on every request from current database state. Nothing here is cached across requests or taken from the client.

## Definitions

| Term | Meaning |
|---|---|
| **Person** | The human making the request: `current_user`, or `current_user.team_actor` when the principal is a team account (switched session, app connection, admin impersonation) |
| **In good standing** | Active, approved, not suspended, not silenced, not a team account, not an anonymous-mode shadow |
| **Writer** | Person in good standing with a `group_users` row for the team group |
| **Manager** | Writer whose row has `owner = true` |
| **May switch** | Manager; feature on; team account active and not suspended; if the team account is a moderator, the manager is staff; the request is an interactive browser session in which the person signed in as themselves (not API key, not app key, not impersonating, not already switched) |
| **Team usable** | Feature on; link exists; team account active, not suspended, not silenced |

## Capability matrix

`✓` allowed, `—` refused. "Staff" means a staff member acting as themselves who holds no role on the team.

| Capability | Admin | Staff | Manager | Writer | Member of public |
|---|---|---|---|---|---|
| Convert, revert, see conversion summary | ✓ | — | — | — | — |
| Post or create a topic as the team (in a team category, visible to the person, team usable) | role needed | role needed | ✓ | ✓ | — |
| Edit a team post as the team (authored by the team account, not a personal message, visible to the person) | role needed | role needed | ✓ | ✓ | — |
| Bypass review before publish | n/a | n/a | ✓ | — | — |
| See the writer of a team post, team edit history | ✓ | ✓ | ✓ | ✓ | — |
| See the writer after the account was reverted | ✓ | ✓ | — | — | — |
| See queued team content of the team | ✓ | ✓ | ✓ | own status only | — |
| Approve or reject queued team content | ✓ | ✓ | ✓ | — | — |
| Change review setting, team categories (only categories the person can see) | ✓ | ✓ | ✓ | — | — |
| Switch into the team account | role needed | role needed | if "may switch" | — | — |
| See the team's session list, end a session | ✓ | — | ✓ | — | — |
| Team tab on the group page | ✓ | ✓ | ✓ | ✓ | — |
| Team notifications, full | role needed | role needed | if "may switch" | — | — |
| Team notifications, limited to what the person can see | role needed | role needed | ✓ | ✓ | — |
| Turn on an automatic joining option for a team group (never for a moderator team account) | ✓ | — | — | — | — |

Category group moderators have no capability here by virtue of that role.

## Rules that hold for every row

1. **No borrowed reading** (FR-024, SC-008). Outside a switched session, no response contains content the person could not read as themselves. The team account's read access is never consulted for visibility.
2. **Posting permission comes from the team account; nothing else does** (FR-021, FR-023). Whether a post or edit is accepted is decided by the team account's permissions. Every other permission check made while acting as the team requires that both the person and the team account pass it.
3. **Uniform refusal** (FR-024). A person with no role on a team cannot distinguish "no such team" from "not on this team" by status, body or timing-relevant code path (the same policy step fails first in both cases).
4. **Removal is immediate** (FR-014, SC-004). The request after a role or standing change is evaluated with the new state, for browser sessions, switched sessions, app connections and push delivery.
5. **No chaining** (FR-018, FR-039). A team account principal holds no role on any team and cannot switch onward.
6. **Feature off** means every capability above except "revert" is refused; team accounts still cannot sign in.

## While switched (or on a team app connection)

Allowed: what the team account can do in day-to-day use, including its personal messages, avatar, profile, preferences and notification settings (FR-038).

Refused, by a shared controller guard **and** by model-level invariants (research R5):

- set or change a password; change, add or confirm an email address
- add a second factor, backup codes, a security key or passkey; link a social login or single sign-on identity
- create an API key or a user API key (other than a team app connection with allowed scopes); authorise an MCP client; request a one-time password
- export, delete, anonymise or merge the account
- enter anonymous mode; switch into another team; impersonate
- convert, revert or change the team's group link; hold a role on its own team

## Direct sign-in to a team account

Refused for every method (password, email link, password reset, passkey, social login, single sign-on, one-time password, global API key acting as the account) at `log_on_user` and at credential lookup, independent of the feature setting. The only principals that can resolve to a team account are a passing switch, a passing team app connection, and existing admin impersonation.

## Test obligations

Each row and rule above maps to at least one request spec that exercises the refusal path, not only the allowed path. Rules 1, 3 and 4 and "Direct sign-in" each get a dedicated spec file (see [quickstart.md](../quickstart.md)).
