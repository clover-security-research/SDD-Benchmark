# Contract: Access Control

The rules here are the ones a mistake would hurt most. Each table should map directly to specs.

## Who is making the request

| Principal | Established by | Can reach |
|---|---|---|
| Affected member | `current_user`, or `appeal_mode_user` while suspended | own cases |
| Accountless party | valid access cookie for that case, party still active | that case and side |
| Reviewer | `current_user` passing "Reviewer access" below | `/review/appeals/*` |
| Anyone else | | `404`, the same for existing and unknown references |

Party and reviewer endpoints use separate controllers and serializers. Party serializers never receive a staff `User`.

## Reviewer access

All must hold, evaluated on every request:

1. Not suspended or silenced.
2. Admin, member of `dsa_appeals_group`, or, when the case is routed to a category team, a current member of that category's moderation groups who can see the category.
3. Not excluded.

**Excluded** (admins included): in `decision_maker_ids`; the affected member; anyone who flagged or reported the content (review scores, review item creator, flag actions, or a notice from one of their confirmed emails); anyone who is a party, by account or confirmed email.

Excluded people get `404` for the case and do not see it in lists. If nobody is eligible, admins see a warning with the reference only.

## Outcome permissions

Checked when the case is decided. The options offered in the interface use the same method.

| Decision | Overturn | Modify |
|---|---|---|
| Post hidden | `can_review_topic?(topic)` (same as **Restore post** in the review queue) | — |
| Post removed | `can_recover_post?(post)` | the same |
| Silenced | `can_unsilence_user?(user)` | also `can_silence_user?(user)` |
| Suspended | `can_unsuspend?(user)` | also `can_suspend?(user)` |
| Account deleted | staff | — |
| No action | `can_review_topic?(topic)`; staff if there is no post | — |
| Other | staff, or `can_review_topic?(topic)` for post content | — |

- **Uphold** needs reviewer access only.
- If the account or post no longer exists, staff is required.
- Reassigning needs admin or appeals group membership. The new assignee must have reviewer access.

## Appeal mode

`appeal_mode_user` is set only when all hold: appeals are enabled; the session token is valid and not an impersonation; the user is active and suspended; the user is not an anonymous shadow; and there is an open case or an appealable decision about them.

`current_user` is always nil in this state.

**Allowed controller actions**

| Purpose | Actions |
|---|---|
| Appeals | all of `dsa_appeals`, `dsa_my_appeals` |
| Session | `session#csrf`, `session#destroy` |
| Assets | `stylesheets`, `theme_javascripts`, `extra_locales`, `svg_sprite`, `highlight_js`, `user_avatars`, `metadata#manifest`, `static#favicon`, `static#service_worker_asset` |
| Site images | `uploads#show`, `uploads#show_short`, `uploads#show_secure`, with anonymous permissions |

Everything else, including plugin routes: `403` for JSON, XHR and non-GET requests; redirect to `/my/appeals` for page visits. MessageBus: `403`.

A spec iterates over all routes and fails when a route outside this list is reachable. That keeps new routes closed by default.

## What each audience receives

| Data | Member side | Submitter side | Reviewer |
|---|---|---|---|
| Decision type, rule, facts, date, deadline | yes | yes | yes |
| Content snapshot and account concerned | yes | only if `submitter_could_read` | yes |
| Own notice text and address | — | yes | yes |
| That a notice or flag exists | **no** | own notice only | yes |
| Other sides, or that they exist | **no** | **no** | yes |
| Moderator, reviewer or flagger identity | **no** | **no** | yes, within existing permissions |
| Own side's representatives (name, email) | yes | yes | yes |
| Access code | own side | own side | **no** |
| Internal timeline, review notes | **no** | **no** | yes, within existing permissions |
| Outcome and reason | yes | yes | yes |

"Facts" are translated text for the decision kind, not the stored English `decision_facts`.

Team signature: the category name is used only if a category team handles the case, that team has at least three members, and the recipient can see the category. Otherwise the site name is used.

## Limits

| Action | Limit |
|---|---|
| Request a code | 5/hour per IP, 3/day per email, 20/hour per case, 100/hour per site |
| Enter a code | 5 per token |
| Join attempts | 10/hour per IP, 20/hour per case |
| Replies and submissions | 10/minute and 100/day per side |
| Evidence uploads | 20/hour per side |

Keys are separate from notice limits. Per-case limits also apply to unknown references, so they reveal nothing.
