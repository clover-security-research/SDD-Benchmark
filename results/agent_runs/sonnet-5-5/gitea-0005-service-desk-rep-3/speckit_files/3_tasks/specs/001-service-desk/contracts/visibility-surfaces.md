# Contract: Visibility surfaces

Rule: a non-agent never sees a desk request, its comments or the reporter's details; only agents see internal notes. Agent = `servicedesk.CanSeeRequest`. "Cond" = `DeskVisibilityCond(doer)` in SQL. Each row needs a test (SC-003, SC-004).

| Surface | Enforcement |
|---------|-------------|
| Repo Issues list, counts and filters | Cond in `IssuesOptions` |
| Issue search (full-text) | Desk requests not indexed; DB path uses Cond |
| Dashboard issue lists, `/issues`, `/pulls` overviews, milestones/labels counts | Cond |
| Direct issue URL, issue partials, attachments, content history, reactions, timeline | `CanSeeRequest` in issue loader → 404 |
| API issue list/get/comments/timeline/labels/assignees/reactions, search | `CanSeeRequest` or Cond; 404 |
| Cross-repo references (`#12`, `owner/repo#12`, xref comments, renderer hover cards) | Reference resolver treats as nonexistent; no xref comment created in other repos |
| Activity feeds, heatmap, RSS/Atom | No feed action recorded for desk requests/comments |
| UI notifications | Recipients restricted to agents |
| Email notifications (watchers, mentions, participants) | Recipients restricted to agents; customers get desk mail only |
| Webhooks | Generic events skip internal notes; desk event |
| Project boards, milestones issue lists | Cond |
| Repo stats/pulse, issue dependency pickers, suggestions/mentions autocomplete | Cond |
| Portal | Own queries: public comments only, participant email must match |
| Escalated issue in target repo | Contains summary, title, labels, back link only |
| Admin/instance issue-related listings | Cond (agent rule applies, no admin bypass of notes beyond agent rule except site admins who are agents by permission) |

Site admins are treated as agents of every desk through normal permission evaluation.
