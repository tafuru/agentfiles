# Manage issue scope

1. Check the intended repository and search open and closed issues using the outcome, symptom and relevant terms. Inspect related PRs and linked issues before deciding a request is new. Paginate where needed. A closed match may indicate a regression.
2. Reuse an existing issue when it covers the same outcome. Report the match if only creation was requested and editing the existing issue would exceed scope. Preserve history and ownership. Avoid duplicate creation, unsolicited reopening, labels or assignment.
3. Use [issue writing](issue-writing.md) for new or revised requirements. Check repository forms and contribution guidance before composing. For a draft, provide the title and body without posting.
4. Split into independently verifiable deliverables when useful. Keep the end-to-end outcome on the parent. When requested, [link sub-issues](#link-sub-issues) and verify the relationship. Use a dependency for a genuine blocker. A numbered reference alone conveys neither relationship.
5. When requirements change, verify the new decision, update the source issue within scope and preserve the reason for significant changes. Keep criteria stable across partial deliveries. Never weaken them solely to match the implementation.

On edits, refresh the body and comments, preserve unrelated sections and existing verified results, and reconcile concurrent changes. Verify the saved title, rendered content, relationships and open or closed state. When the item is ready to close, follow [issue completion](issue-completion.md).

## Link sub-issues

Use GitHub's native parent relationship. If a connector lacks this operation or fails partway through, continue with authenticated `gh` on the same host and account within the original authorization. A connector error alone is no reason to stop or ask the user to link issues manually.

1. Confirm the parent URL and the child's repository. Check for an existing child before creating one. After an uncertain write, recover the child from the response or search open and closed issues. Never repeat a create request while its outcome is unclear.
2. For a new child, use `gh issue create --repo "$child_repo" --parent "$parent_url" --title "$title" --body-file "$body_file"` and capture the returned issue URL. If the CLI lacks `--parent`, create the child once without that flag. If only creation succeeds, keep the URL and continue with the existing child.
3. Read the child's parent with `gh issue view "$child_url" --json url,parent` or the REST lookup below. Compare the full parent URL or repository and issue number. If the intended parent is present, the work is done. Preserve a different parent unless reassignment was explicitly authorized. A failed lookup alone does not establish that the child has no parent.
4. For an unparented child, use the [sub-issue API](https://docs.github.com/en/rest/issues/sub-issues) through `gh api`. Use the child's numeric REST `id` and the appropriate `OWNER/REPO` path for each issue under the same owner. Omit `replace_parent`. Reserve `gh issue edit --parent` for explicit reassignment because it can overwrite a parent set between the read and the write.

```sh
child_id=$(gh api "repos/$child_repo/issues/$child_number" --jq .id) &&
  gh api --method POST "repos/$parent_repo/issues/$parent_number/sub_issues" -F sub_issue_id="$child_id"
```

After each write, including a timeout or conflict, read back the parent before retrying. Use `gh api "repos/$child_repo/issues/$child_number/parent" --jq .html_url` or the CLI lookup above. If needed, check the intended parent's paginated `sub_issues` list for the child ID. When another parent appears, preserve it and report the conflict. Never infer success from a body reference.

Report verified links and unfinished operations separately. If access is denied, identify the specific permission or policy blocking the operation.
