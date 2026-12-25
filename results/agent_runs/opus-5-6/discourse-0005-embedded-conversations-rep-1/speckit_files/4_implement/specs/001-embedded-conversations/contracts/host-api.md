# Contract: host pages and admin

## Host page (`/embed-hosts/:id`)

JSON endpoints in `EmbedHostsController`. Every action loads the host through `guardian.can_manage_embed_host?`: an admin, or a current member of its team. Others get 404. All return 404 while the feature is off.

| Call | Purpose | Success |
|---|---|---|
| `GET /embed-hosts/:id.json` | Host, settings, key status, last feed check, 30-day report | 200 |
| `PUT /embed-hosts/:id.json` | `commenting_enabled`, `sign_in_url`, `feed_url`, `category_id` | 200 with the host |
| `POST /embed-hosts/:id/key.json` | Generate or rotate | 201 `{"key", "previous_key_expires_at"}`, the only time a key is returned |
| `DELETE /embed-hosts/:id/key.json` | Revoke all keys and sessions now | 204 |
| `GET /embed-hosts/:id/categories.json` | Categories that may be chosen | 200 |
| `GET /embed-hosts/:id/commenters.csv?from=&to=` | Commenter list | 200, streamed |

- **Fields a team cannot change** (hostname, paths, publishing user, tags, team, intranet): a request that includes one is refused with 403, not silently ignored.
- **Category**: for team members, the *team group* must have permission to create topics there, or the category must let everyone do so. The member's other groups do not count. Checked again on save. Admins may choose any.
- **Key status** is `none`, `active` or `unreadable`, with creation time and any previous key's expiry.
- **Report**: articles the viewer can read, with comment counts; active commenters; readers signed in; share who continued. Comments are visible, regular, non-first posts by real users.
- **CSV columns**, in order: `host_reader_id`, `username`, `name`, `avatar_url`, `comments_count`, `last_commented_at`. Only articles the downloader can read are counted. If one member has several reader ids, the most recently seen is used.
- Response excerpt, feed addresses and names are rendered as text.

`current_user` gains `embed_hosts: [{id, host, allowed_paths}]` for the user menu. It lists hosts run by the user's groups, for admins too, and is present only when the feature is on and the list is not empty. The `User` model's `Fields` type changes with it.

## Admin (`/admin/customize/embedding`)

`Admin::EmbeddableHostsController` create and update also accept:

| Field | Rule |
|---|---|
| `team_group_id` | Not automatic, not self-joinable. Changing or removing an existing team requires `confirm_team_change: true`. Without it the reply is 422 with a warning that readers cannot sign in until a new key is installed. |
| `intranet` | Refused with 403 unless `allow_intranet_embeddable_hosts` is on |

The embedding page also receives `can_use_intranet_hosts` and `warnings`: `team_group_self_joinable`, `account_limit_reached` (for 24 hours) and `no_team_assigned`.

Host create, update and delete remain admin-only.
