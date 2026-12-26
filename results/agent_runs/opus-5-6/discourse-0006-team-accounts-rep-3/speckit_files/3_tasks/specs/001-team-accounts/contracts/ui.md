# Contract: User Interface

Strings go in `client.en.yml` in sentence case, with placeholders. Use ui-kit and FormKit, BEM classes, and existing icons.

| Surface | Behaviour |
|---|---|
| **Composer author picker** | Shown in team categories for topics and replies, and when editing a team post. Options: *Me*, then each team, with avatars. A disabled *Me* explains why (for example, a closed topic). Keyboard and screen reader accessible. Changing category to one without teams resets it to *Me* and says so |
| **Reply button** | Shown when the person can reply only as the team, with the team preselected |
| **Post menu** | *Edit* on team posts for team members. If the person could also edit as themselves, the picker offers both and defaults to the team |
| **After submit, review on** | Composer closes with "Sent for review". Nothing appears in the topic |
| **Decision on a submission** | The writer gets a notification in their own account saying it was approved (with a link) or rejected (with the reason, if given) |
| **Refused submit** | Composer stays open with the text and the reason |
| **Below a team post** | "Written by @alice", or "Written by you" for the writer. "Written by a deleted user" after deletion |
| **Edit history** | Editor is the team, with the person's name beside it for permitted viewers |
| **User menu, profile tab** | *Switch to @Support* for each managed team |
| **Switched banner** | On every page: "You are working as @Support", with *Switch back*. Not dismissible |
| **Session ended** | Dialog: "You no longer manage @Support", with *Return to my account* |
| **User menu, team tab** | One per team, with title, excerpt and unread count. The avatar badge adds personal and team counts |
| **Group page, Team tab** | Managers, writers, categories, review setting, recent posts. Controls are read-only for writers |
| **Group settings** | Free joining is disabled with an explanation. Email domains are read-only for non-admins |
| **Review queue** | Team submission card: writer, destination, and full text or a diff. *Approve* and *Reject* only |
| **Admin user page** | *Convert to team account* wizard: group, categories, confirmation from the preview. Also *Revert*, which asks for an email |
| **Admin webhooks** | *Include who wrote team posts*, off by default, with a warning |
