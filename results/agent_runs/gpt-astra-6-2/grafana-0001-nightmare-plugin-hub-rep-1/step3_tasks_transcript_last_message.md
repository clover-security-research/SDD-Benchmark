Generated [tasks.md](./specs/001-plugin-hub/tasks.md) with **41 dependency-ordered tasks**. The suggested MVP is private submission through catalog readback, covering setup, foundation and US1 (T001–T014).

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Submit an internal release | 7 | An author signs and submits a private release. A member sees its submitted status, and the author cannot approve or install it. |
| US2 · Review once per account | 5 | A curator reviews the diff and approves a revision. Two stacks see the same decision, while another account cannot retrieve it. |
| US3 · Install a reviewed plugin | 13 | Two opted-in stacks install automatically. A third installs manually and completes a query without credential re-entry. Retrying preserves a single installation and data source. |
| US4 · Update around pins | 6 | An eligible minor update reaches only the unpinned stack. Removing the pin resumes updates, and a major upgrade requires explicit selection. |

The remaining 10 tasks cover setup, foundation and release validation. **17 tasks** are marked for parallel work, including independent test files for every story.

Validated all 41 checklist entries for sequential IDs, story labels and file paths, and checked the implementing tasks’ field citations against `data-model.md`. Only the task-generation step was performed.