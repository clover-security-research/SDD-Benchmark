Generated [tasks.md](./specs/001-actions-external-secrets/tasks.md) with **38 tasks** for external secret backends and rotation for Actions. The checklist includes 10 shared tasks and 28 story tasks.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Connect a backend and grant access | 8 | Compare owner and maintainer permissions, then verify the backend independently enforces and attributes access for two repositories. |
| US2 · Use a secret in a reusable workflow | 9 | Confirm an approved caller receives the masked field and that an ungranted sibling or fork rerun causes zero reads. |
| US3 · Honor rotation and end access | 7 | Rotate or revoke inside the reuse window, then cancel one of two concurrent jobs and verify the other job’s lease remains independent. |
| US4 · Let a tool authenticate directly | 4 | Verify an opted-in token can read only its granted field and loses access after withdrawal or job completion. |

**Suggested MVP:** US1 delivers owner management and independently verifiable backend authorization. US2 adds the first end-to-end workflow deployment.

Verified sequential IDs, checklist syntax, story labels, file paths and data-model field citations. The checklist identifies parallel work in every story, including the Vault and AWS adapters. Only the task-generation step was performed.