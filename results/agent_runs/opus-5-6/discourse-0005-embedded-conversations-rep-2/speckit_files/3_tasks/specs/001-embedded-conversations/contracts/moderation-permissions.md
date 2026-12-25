# Contract: Host Team Moderation

## The rule

`Guardian#is_embed_host_moderator?(topic)` is true only when all of these hold:

1. `embedded_conversations_enabled` is on.
2. The topic is a regular, undeleted topic that this person can read.
3. `topic_embeds.embeddable_host_id` names a host.
4. The person is currently in that host's team group.

It does not depend on the category or on `enable_category_group_moderation`. Reading rights come only from the category, as for anyone else.

## Permissions

"Article" means the team's own host's article. For every other topic, the team has only the rights they already had.

| Action on an article | Host team | Enforced in |
|---|---|---|
| See hidden and deleted comments | Yes | `can_see_post?`, `can_see_hidden_post?`, `can_see_deleted_post?`, `filter_visible_posts*`, `TopicView#unfiltered_posts` |
| Delete and restore comments | Yes | `can_delete_post?`, `can_recover_post?`, `PostDestroyer` |
| Hide a comment | Yes | Existing "take action" on a flag, hide option only: `PostActionCreator`, `flag.gjs` |
| Close and open | Yes | `can_close_topic?`, `can_open_topic?` |
| Pin in the category and unpin | Yes | `can_pin_unpin_topic?` |
| Pin globally or make a banner | No | |
| Unlist and relist | Yes | `can_toggle_topic_visibility?` |
| View and handle flags and held comments | Yes | `can_review_topic?`, `can_see_review_queue?`, `reviewable_post_scope`, `Reviewable.viewable_by` |
| Edit comments or the article, including from the review queue | No | "Agree and edit" and raw editing withheld |
| Delete the topic; archive, move, split, merge; change title, tags or slow mode; staff notes; whispers | No | Existing aliases are not extended |
| Silence, suspend or delete accounts | No | Existing checks refuse |
| See email or IP address, raw email, admin user pages | No | Existing checks refuse |

Rights someone has for another reason, such as being a moderator, category moderator or trust level 4 member, are unaffected.

## Review queue

- Types: `ReviewableFlaggedPost`, `ReviewableQueuedPost` and `ReviewablePost`, whose `topic_id` is an article of the team's host and whose category they can read.
- A listing filter, a single item, an action and a bulk action all go through `Reviewable.viewable_by`.
- Live updates (`/reviewable_action`, `/reviewable_claimed`, reviewable counts) include the team's group for these items only.
- Moving the topic to another category does not affect access, unless the team cannot read the new one.

## Records

Actions are recorded in the staff action log and review history with the team member as actor. Approval and rejection of held comments, which are currently logged only for staff, are also logged for host teams. Authors are told "the moderators" acted.

## Required tests

Each row above, for each of these topics: own article; own article in a category the host no longer uses; an ordinary topic in the same category; another host's article; own article in a category the team cannot read. Repeat after the person leaves the group and with the feature off.

Every response in the review queue, topic and host page is searched for the email and IP addresses of all test accounts.
