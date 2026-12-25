# Contract: Authorization rules

These rules are the acceptance contract for guardian methods and request specs. Each is evaluated on every request against the specific case; none is cached on the session or the case.

## Feature gate

`Dsa::Appeals.active?` = `dsa_appeals_enabled` and `dsa_reporting_enabled`. When false: all `/appeals` and `/review/appeals` endpoints return `404`, case-access grants are not honoured, suspended sign-in behaves as today, decision messages use the email line. Records are untouched.

## Identity sources

| Source | Produces | Usable for |
|---|---|---|
| Normal session, not suspended | `current_user` | Party endpoints (as member party), reviewer endpoints |
| Browser auth cookie of a suspended account, token created after `suspended_at`, account eligible | `appeal_mode_user` (and `current_user` is `nil`) | Party endpoints only |
| Case-access cookie grant | One party in one case | Party endpoints for that case only |
| API key, user API key, shared-session header of a suspended account | nothing (`403` as today) | — |
| Case reference, link in an email, unsubscribe key | nothing | — |

Appeal-mode eligibility: account active; currently suspended; has an appeal with status `open`/`under_review`, or a case with `target_user_id` = account, type not `other`, `appealable_until` in the future and no decided appeal.

## Party rules

| Rule | Check |
|---|---|
| P1 | The acting party is an active (`removed_at` null) party row of the requested case. Otherwise the uniform `404`. |
| P2 | A party row with `user_id` can be acted as only through that account's session or appeal mode, never through a case-access grant. |
| P3 | A representative has exactly the read and write scope of its root party's conversation and cannot manage representatives. |
| P4 | Reads return only the acting party's conversation (root party + its representatives + team replies in it). |
| P5 | Writes require an appeal that is not decided, a case inside its window for the first filing, and a decision type that is appealable in-product. |
| P6 | Evidence items and files are readable only within the conversation they belong to. |
| P7 | Forum-link cards are shown to a party only if `party_could_view` was true and the party can view the post now, or the post is the party's own content concerned in the case. |
| P8 | A member suspended or silenced may write in their own case. No site posting permission is consulted. |

## Reviewer rules

`can_see_appeals_queue?`: admin, member of `dsa_appeals_group`, or member of any category moderation group when category routing and category group moderation are on.

`routed_team_member?(appeal)`:

- routed to a category: user is currently in a moderation group of that category and may currently moderate that category; or
- routed to the appeals group: user is currently in `dsa_appeals_group`; or
- user is an admin.

`conflicted?(appeal)` — true when any holds, **for every role including admin**:

- user is `dsa_cases.decided_by_id`;
- user is the statement's `classified_by_id`;
- user is `dsa_notices.closed_by_id` of the notice behind a `no_action` case;
- user is a party of the case (any role);
- the decision-maker is unknown (backfilled) and the user appears in the original reviewable's history.

| Method | Definition |
|---|---|
| `can_see_appeal?` | `routed_team_member?` and not a party. A conflicted non-admin sees the list row only; a conflicted admin may read the full record. |
| `can_handle_appeal?` | `routed_team_member?` and not `conflicted?`; for a category-routed case the user must also be permitted to apply the outcome to that post themselves. Required for assign-to-self, reply, decide, retry. |
| `can_reassign_appeal?` | admin or appeals-group member, and not `conflicted?`. The target must satisfy `can_handle_appeal?`. |
| `can_close_dsa_notice?` | member of the notice group (or admin) who can see the notice message. |
| `can_export_entity?("dsa_appeals_register")` | admin only. |

Routing invariants:

- Account measures (`silenced`, `suspended`, `account_deleted`) and `no_action` are never routed to a category team.
- If no member of the routed category team satisfies `can_handle_appeal?`, the appeal is re-routed to the appeals group. If nobody satisfies it anywhere, the appeal stays unassigned, admins are alerted, and it cannot be decided.

## Outcome application

Runs as a background job with no acting-user permissions. It changes only state whose current markers equal those recorded in `dsa_cases.measures` (see research D10) and re-validates `modified_until` against the then-current end date. It takes effect at most once per appeal.

## Negative cases that must have a request or system spec

1. Member requests another member's case reference → same response as a non-existent reference.
2. Verified address not associated with the case → no grant, no email sent, same on-screen result.
3. Case-access grant for case A used on case B → uniform `404`.
4. Removed representative within 30 days → uniform `404`.
5. Affected member's payload contains no notice submitter data and vice versa; neither contains any staff identifier (asserted on raw JSON, emails and the case file).
6. Appeal-mode session calling each of: topic list, topic view, post create, PM create, like, flag, profile update, user search, uploads, drafts, notifications, MessageBus poll, `/session/current` → refused or redirected.
7. Token created before `suspended_at` → no appeal mode.
8. User API key or API key of a suspended account → `403`.
9. Decision-maker who is an admin: assign, reply, reassign, decide → `403`, appeal unchanged.
10. Reviewer removed from the category group after assignment → `403` on the next action.
11. Party of the case who is also in the appeals group → cannot see or handle it as reviewer.
12. Moderator requests the export → `403`.
13. Evidence file requested by id from another case or conversation → uniform `404`.
14. Feature turned off → all of the above endpoints `404`; turning it back on restores cases.
