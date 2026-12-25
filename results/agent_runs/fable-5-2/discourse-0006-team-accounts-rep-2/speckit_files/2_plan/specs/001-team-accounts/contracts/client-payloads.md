# Contract: Serializer additions and UI surfaces

**Feature**: `001-team-accounts` | **Spec**: [../spec.md](../spec.md) | **Rules**: [authorization.md](./authorization.md)

Attributes below are added to existing serializers. Each is **omitted** (not `null`) when its condition is false, so absence is the default for every existing client. Where a serializer feeds a typed frontend model, the model's `Fields` interface and type test are updated in the same change.

## 1. Current user (`CurrentUserSerializer`)

| Attribute | Present when | Shape |
|---|---|---|
| `team_accounts` | feature on and the user is a Member of at least one team, in good standing, not switched | array, below |
| `switched_team_account` | the session is switched | `{ "id": 3, "username": "Support", "switched_by": { "id": 77, "username": "alice" } }` |

```json
{
  "team_accounts": [
    {
      "id": 3,
      "user_id": 120,
      "username": "Support",
      "name": "Support",
      "avatar_template": "...",
      "group_name": "support-team",
      "role": "writer",
      "can_switch": false,
      "category_ids": [5, 9],
      "review_before_publish": true,
      "unread_notifications": 4
    }
  ]
}
```

- `category_ids` only lists categories the user can see.
- These values drive what the interface offers. They grant nothing: every action is re-checked on the server.
- Frontend: `frontend/discourse/app/models/user.ts` `Fields`.

## 2. Post (`PostSerializer`, and therefore topic JSON and `WebHookPostSerializer`)

| Attribute | Present when | Shape |
|---|---|---|
| `team_writer` | post has an authorship row and the viewer is in the attribution audience for its team | `{ "id": 78, "username": "bob", "name": "Bob", "avatar_template": "..." }` or `{ "removed": true }` |
| `team_written_by_me` | post has an authorship row whose writer is the viewer | `true` |
| `can_edit_as_team` | post's author is a team account the viewer may act as, the viewer can see the post, and the team account may edit it | team account id, e.g. `3` |

- `yours`, `username`, `user_id`, `can_edit` keep their existing meaning (the team account is the author; `yours` is false for the writer).
- Loaded in one query per topic page; no per-post queries.
- Frontend: `frontend/discourse/app/models/post.ts` `PostFields`.

## 3. Post revision (`PostRevisionSerializer`)

| Attribute | Present when | Shape |
|---|---|---|
| `team_writer` | revision has an authorship row and the viewer is in the attribution audience | as §2 |

`username`, `display_username`, `acting_user_name`, `avatar_template` continue to name the team account.

## 4. Session list (`UserAuthTokenSerializer`)

| Attribute | Present when | Shape |
|---|---|---|
| `switched_by` | the listed session is a manager's session currently switched into this account | `{ "id": 77, "username": "alice" }` |

## 5. Group (`GroupShowSerializer`)

| Attribute | Present when | Shape |
|---|---|---|
| `team_account_id` | the group backs a team account and the viewer is a Member or Staff | `3` |

Drives the Team tab on the group page. Not exposed to other viewers.

## 6. Admin user (`AdminDetailedUserSerializer`)

| Attribute | Present when | Shape |
|---|---|---|
| `team_account` | the user is a team account | `{ "id": 3, "group": { "id": 41, "name": "support-team" } }` |
| `can_convert_to_team_account` | viewer is admin, feature on, and no account-level blocker applies | `true` |
| `reverted_team_account` | the user is a reverted team account awaiting recovery | `true` |

## 7. New-post result (`NewPostResultSerializer`)

| Attribute | Present when |
|---|---|
| `team_review: true` | the submission was held for the team's review |

---

## UI surfaces

Built from ui-kit primitives and FormKit; BEM class names; all strings translatable in sentence case.

| Surface | Location | Behaviour |
|---|---|---|
| Author chooser | composer, beside the action title | Shown only when creating a topic or reply in a team category of one of `team_accounts`, or editing a post with `can_edit_as_team`. Options "Me" and each applicable team. Default "Me"; last choice remembered per topic on the device. When a team is chosen: team avatar shown, `as_team_account_id` sent, reply presence not announced, optimistic post rendered as the team. Editing a team post fixes the choice to that team. |
| Held notice | composer result | "Awaiting approval by a team manager" when `team_review` is returned |
| Edit button | post menu | Shown when `can_edit` or `can_edit_as_team` |
| "Written by" line | post metadata; revision modal | Rendered from `team_writer`; "Written by you" from `team_written_by_me`; "Writer removed" when `removed` |
| Team tab | user menu | One tab when the user has `team_accounts`; lists via http-api §E1; badge adds `unread_notifications`; refreshes on the MessageBus ping |
| Switch to … | user menu profile tab | One entry per team with `can_switch`; calls §D1 then reloads |
| Switched banner | site header, every page | "You are working as @Support — Switch back"; shown from `switched_team_account`; calls §D2 then reloads |
| Team tab | group page (`/g/:name/team`) | From http-api §B1–B4: managers and writers, categories and review setting (editable by managers/staff with FormKit), recent posts with writers (attribution audience), own held items |
| Convert / revert / recover | admin user page | Convert opens a modal: choose or create group, choose categories, then a confirmation step showing counts and enrolment routes with a required acknowledgement checkbox. Revert confirms. Recover takes the new email address. |
| Team accounts list | admin area | From §A5/A6; available when the feature is off |
| Held team items | review queue | Two reviewable types; edit items show a diff of current and proposed; "stale" state disables approve |
| Session list | preferences → security | Shows "Signed in via Switch by @alice" from `switched_by` |
| Unavailable while switched | preferences | Password, email, second factor, passkeys, linked accounts, API keys, delete account, anonymous mode are hidden; the server refuses them regardless |
