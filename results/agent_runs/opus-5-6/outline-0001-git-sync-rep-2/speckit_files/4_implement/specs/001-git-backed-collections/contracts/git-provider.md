# Contract: Git Provider

Internal interface in `plugins/git-sync/server/providers/`. The sync engine depends only on this. All implementations pass one shared test suite with recorded responses.

```ts
interface GitProvider {
  /** Read repository details, including reported write access. */
  getRepository(): Promise<{ canWrite: boolean | undefined; warnings: string[] }>;
  /** @throws branch_not_found */
  getHead(): Promise<string>;
  /** Every entry below the folder. Never partial. @throws folder_not_found */
  listFiles(commit: string, folder: string): Promise<GitTreeEntry[]>;
  readBlob(sha: string, maxBytes: number): Promise<Buffer>;
  /** Look up one file outside the listed folder, such as an image. It is read with `readBlob`. */
  findFile(commit: string, path: string): Promise<GitTreeEntry | undefined>;
  /** The latest commit at or before `commit` that touched the path. */
  getLastCommit(commit: string, path: string): Promise<GitCommitInfo>;
  /** Commits between two points, or undefined if unrelated or too many. */
  listCommits(from: string, to: string): Promise<GitCommitInfo[] | undefined>;
  /** @throws StaleBranchError if the branch or an affected file moved */
  commit(input: GitCommitInput): Promise<{ sha: string; parent: string }>;
}

interface GitTreeEntry {
  path: string;
  sha: string;
  type: "file" | "symlink" | "submodule";
}

interface GitCommitInput {
  /** The head this change was planned against. */
  base: string;
  message: string;
  author: GitIdentity;
  committer: GitIdentity;
  changes: Array<
    | { type: "create"; path: string; content: Buffer }
    | { type: "update"; path: string; content: Buffer; previousSha: string }
    | { type: "move"; path: string; previousPath: string; previousSha: string; content: Buffer }
    | { type: "delete"; path: string; previousSha: string }
  >;
}
```

Links for people are built by `getGitPathUrl` and `getGitCommitUrl` in `shared/utils/git.ts`, as the client needs them too.

## Guarantees

- `listFiles` returns everything or throws. A truncated listing must never reach the planner.
- `folder_not_found` is thrown for a missing folder even where the server returns an empty list.
- `commit` is atomic and never forces. If `parent` differs from `base`, the caller observes again before advancing the last synced commit.
- `commit` is never repeated automatically after an unclear result such as a timeout. The next round finds out from the tree.
- All requests go through `GitHttpClient`, which applies [research R4 to R6](../research.md).
- The token is sent only in a header: `Authorization` for GitHub and Gitea, `PRIVATE-TOKEN` for GitLab.
