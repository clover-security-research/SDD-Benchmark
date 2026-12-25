# Contract: host team permissions

`can_moderate_embed_article?(topic)` is true only when **all** hold:

1. The feature is on and the user is not suspended or silenced.
2. The topic is a regular topic, not a private message.
3. `topic_embeds.embeddable_host_id` names a host whose `team_group_id` is one of the user's current groups.
4. `can_see_topic?(topic)` is true.

The category's own moderation groups and `enable_category_group_moderation` play no part and are never changed.

## Granted for those topics

| Action | Method changed |
|---|---|
| See and handle flags and held comments | `can_review_topic?`, `reviewable_post_scope`, `can_see_review_queue?`, `Reviewable.viewable_by` (types `ReviewableFlaggedPost`, `ReviewableQueuedPost`, `ReviewablePost` only) |
| Receive review counts | `Jobs::NotifyReviewable` |
| Hide a comment not yet flagged | `PostActionCreator` `take_action`, and the matching flag dialog option |
| See hidden and deleted comments on the forum | `can_see_post?`, `can_see_hidden_post?`, `can_see_deleted_posts?` when given the topic, `filter_visible_posts` |
| Delete and restore comments | `can_delete_post?`, `can_recover_post?`, `can_moderate_topic?` |
| Close and open | `can_close_topic?`, `can_open_topic?` |
| Pin and unpin in the category | `can_pin_unpin_topic?` (`pinned` only; `pinned_globally` still needs `can_moderate?`) |
| List and unlist | `can_toggle_topic_visibility?` |

`can_moderate_topic?` is needed so `PostDestroyer` deletes at once and does not merely mark a post as withdrawn by its author.

## Not granted

| Action | How it is kept closed |
|---|---|
| Edit others' posts or titles | `can_edit_post?` and `can_edit_topic?` unchanged; "agree and edit" hidden unless `can_edit_post?`; no editable fields on held comments |
| Merge posts | `PostMerger` also requires staff, trust level 4 or category moderation |
| Move posts or topics, split, archive, slow mode, timers, staff notes, banners | Aliases separated from the methods above |
| Delete the article topic | `can_delete_topic?` unchanged |
| Silence, suspend or delete accounts | `can_suspend?`, `can_silence_user?`, `can_delete_user?` unchanged |
| See email or IP addresses, raw emails | Existing serializer rules unchanged and covered by specs |
| Private messages | Rule 2 above |
| Other topics in the same category | Rule 3 above |

## Inside the embed

None of this applies in the embed. The list always excludes hidden and deleted posts, whoever asks (FR-027).

## Records

Actions go through the existing services, so they appear in review history and the staff action log as category moderators' actions do. Notices keep the existing wording, "the moderators".
