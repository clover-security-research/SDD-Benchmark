Generated [tasks.md](./specs/001-support-desk/tasks.md) for **Support Desk**. All **49 tasks** passed checklist validation for sequential IDs, file paths and story labels. Nine tasks cover setup, shared foundations and final validation. The remaining 40 map to the six user stories.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Email threading | 8 | A headerless reply stays on the original ticket, and a copied colleague receives one invitation even after replay. |
| US2 · Agent workflow | 7 | A verified mobile agent can assign and annotate privately. Only a public answer counts toward first response. |
| US3 · Customer portal | 8 | Two customers see only their own correspondence and files. Removing a participant revokes access mid-session. |
| US4 · Shared macros | 7 | Composer, email, API and timed rules apply the same authorized actions in order with the correct author. |
| US5 · Diagnostic files | 5 | A successful fetch attaches one complete file. A failed fetch retains the link and stops after two retries. |
| US6 · Conversion and reporting | 5 | Repeated conversion preserves reference order, leaves the other inbox untouched and produces role-scoped reports. |

**Suggested MVP:** Setup, foundation and US1, through T015. This delivers reference-based email threading and participant invitations. US3 adds link redemption and customer downloads, completing the P1 pilot alongside US2.

The checklist identifies parallel work within every story. After P1, macro automation, file ingestion and reporting can proceed concurrently with coordination on shared routes and plugin registration.