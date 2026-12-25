# Contract: Visibility

Who may see what, on every surface (FR-035 to FR-041, SC-005). This is also the checklist for the visibility tests.

## Roles

| | Request and public messages | Internal notes | Contact details | Ordinary issues, code |
|---|---|---|---|---|
| Agent | yes | yes | yes | as permitted otherwise |
| Participant, in customer view | own requests | no | names or addresses of message authors only | no |
| Anyone else, including request authors, repository readers, Actions tokens, deploy keys and the bot | no | no | no | as permitted otherwise |

"No" means the same status and text as for something that does not exist. Site administrators and repository admins are agents, because they have write access.

## Surfaces

| Surface | Agents | Others |
|---|---|---|
| `/{owner}/{repo}/desk[/{index}]` | shown | 404 |
| `/{owner}/{repo}/issues/{index}`, `/pulls/{index}` | redirect to the desk page | 404 |
| Issue lists and their counts (repository, organization, dashboard), pinned issues | never listed | never listed |
| Issue search, code comments search, global search | only the search on the Desk tab | never listed |
| Label, milestone and repository counts | requests not counted | requests not counted |
| Milestone page, project boards | listed | card and its count left out |
| Reference, link preview, issue tooltip | title shown | plain text, as for an unknown number |
| "Referenced from" entries on other issues | shown | left out |
| Suggestions for `#` and `@`, poster and assignee filters | requests and agents shown on desk pages only | left out |
| Activity page, feeds, RSS, heatmap, contribution statistics | not included | not included |
| In-app notifications and their API | shown while the person is an agent | left out, also ones already stored |
| Issue emails | sent | not sent |
| Content history | shown | 404 |
| Attachments | served | 404, except through the customer view |
| Issue, comment, timeline, label and attachment API | 404; use the desk API | 404 |
| Webhooks | only with the `service_desk` event, see [webhooks.md](./webhooks.md) | |
| Actions, project workflows, commit and pull request keywords | no Actions run; keywords only if the actor is an agent | no effect |
| Repository export through the API, migration | not included | not included |
| Audit log | desk actions without title or contact details | |
| Metrics endpoint, `doctor` | counts exclude requests | |

## Rules for changes

- Functions that find issues from user input exclude requests by default.
- A page showing requests must load permissions of the current person first.
- A test on a public and on a private repository visits each surface as anonymous visitor, reader, code-only member, participant and agent, and looks for a unique text in the title, body, note, attachment name and contact details.
