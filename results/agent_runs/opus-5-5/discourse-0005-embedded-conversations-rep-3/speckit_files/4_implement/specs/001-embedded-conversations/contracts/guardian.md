# Contract: Authorization matrix

Terms:

- **Team member**: a user in the host's `group_id`.
- **Article of H**: see [data-model.md §3](../data-model.md#3-topicembed--article-topic-existing-table-topic_embeds-extended).
- **Reader**: the user behind a valid embed session for H.

The flag must be on for every "yes" in the tables below.

## New Guardian API (`lib/guardian/embed_host_guardian.rb`)

| Method | Returns true when |
|--------|-------------------|
| `can_manage_embeddable_host?(host)` | admin, or a team member of `host` |
| `can_change_embeddable_host_intranet?(host)` | admin |
| `is_embed_host_moderator?(topic)` | the topic is an article of a host whose team includes the user, **and** `can_see_topic?(topic)` |
| `is_topic_group_moderator?(topic)` | `is_category_group_moderator?(topic.category) \|\| is_embed_host_moderator?(topic)` |
| `embed_host_moderated_topic_ids_scope` | SQL subquery of topic ids for the above (used by the reviewable and post scopes) |

## Matrix

| Action | Admin | Moderator | Team member of H | Team member of other host | Reader (session for H) | Visitor |
|--------|:----:|:----:|:----:|:----:|:----:|:----:|
| Open host page / API of H | yes | no¹ | yes | 404 | 404 | 404 |
| Change H team | yes | no | no | no | no | no |
| Change H intranet / ranges | yes | no | no (read-only flag) | no | no | no |
| Rotate / revoke H key, H settings, CSV | yes | no¹ | yes | no | no | no |
| See flags on article topic of H in review queue | yes | yes | yes | no | no | no |
| Hide / delete / close / pin / unlist in article of H | yes | yes | yes | no | no | no |
| Same actions on a non-article topic in the same category | yes | yes | **no** | no | no | no |
| See reader email / IP | yes | per existing settings | **no** | no | no | no |
| Read comments of article in restricted category | yes | yes | if `can_see` | if `can_see` | if `can_see` | teaser |
| Post comment to article of H | — | — | — | — | yes, if commenting on, TL ok, can post, topic open & visible | no |
| Post via H session to a non-article topic, a PM, or another host's article | — | — | — | — | **no** | no |
| Edit / delete own embedded comment | — | — | — | — | yes (forum rules) | no |
| Edit / delete others' comments via embed | — | — | — | — | **no** | no |

¹ Moderators who are not in the team have no host page access. This matches the spec, which grants the page to team members and admins only.

## Call-site changes

Each topic-scoped use of `is_category_group_moderator?(topic.category)` is replaced by `is_topic_group_moderator?(topic)`:

- `lib/guardian/topic_guardian.rb`: `can_review_topic?`, `can_perform_action_available_to_group_moderators?` (and its aliases).
- `lib/guardian/post_guardian.rb`: hide, delete, edit and see-hidden checks, and `reviewable_post_scope` (OR the host scope).
- `lib/new_post_manager.rb`, `lib/validators/post_validator.rb`, `app/serializers/post_serializer.rb`: wherever a topic is in hand.
- `app/models/reviewable.rb`: in `viewable_by`, the early return also admits `user.embed_host_moderator?`, and the SQL ORs `reviewables.topic_id IN (host-moderated topic ids)`.

Category-scoped uses (category settings, `topics_filter.rb` category lists, `moderated_category_ids`) stay unchanged, so no category-wide rights are granted.
