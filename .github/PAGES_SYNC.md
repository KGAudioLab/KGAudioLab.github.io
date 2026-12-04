# Syncing the Valkgardr Pages repository

`sync-valkgardr-pages.yml` copies the published `main` commit from
`KGAudioLab/KGAudioLab.github.io` to `valkgardr/valkgardr.github.io` after GitHub's
built-in **pages build and deployment** workflow completes successfully.
It can also be run manually by `Xiaohan-Tian` from `main`.
GitHub registers the built-in workflow as `pages-build-deployment`; the trigger
uses that workflow name rather than its human-readable run title.

## What is synchronized

The destination receives the same commit, all tracked files (including
`kgstudio/`, `instvela/`, and `.github/`), and the history reachable from that
commit. No site build or local folder modification is involved. Other branches,
tags, repository settings, Actions secrets, and untracked local files are not
copied. The source-repository check makes the copied sync workflow inert in the
destination, so publishing the mirror cannot create a sync loop.

`deploy-valkgardr-pages.yml` handles destination hosting: a push to the mirrored
`main` packages the static site and deploys it with GitHub's official Pages
actions. Its repository guard disables it in KGAudioLab. Manual deployment and
reruns require `Xiaohan-Tian`. Deployment uses the destination's built-in
`GITHUB_TOKEN`; the sync token needs no extra permissions.

The first push creates `main` in the empty destination. Later pushes are fast
forwards or no-ops. No history is force-pushed or deleted. Keep the destination
as a mirror: commits made only there will cause the sync to fail rather than
silently overwrite them. An older publication finishing late cannot roll back a
newer commit. Sync runs are serialized.

## Create the fine-grained personal access token

The token belongs to your personal GitHub account; its **resource owner** is the
Valkgardr organization. Sign in as `Xiaohan-Tian`, with write access to the target
repository.

1. Open [fine-grained personal access tokens](https://github.com/settings/personal-access-tokens).
   Choose **Generate new token**.
2. Name it `Valkgardr Pages sync` and choose an expiration, such as 90 days
   (subject to the organization's policy).
3. Set **Resource owner** to `valkgardr`.
4. Set **Repository access** to **Only select repositories**, then select only
   `valkgardr.github.io`.
5. Grant these **Repository permissions**:
   - **Contents: Read and write** — push commits to `main`.
   - **Workflows: Read and write** — the complete mirror includes files in
     `.github/workflows/`.
   - **Metadata: Read-only** — included automatically by GitHub.
   Leave other permissions unselected. No Actions, Pages, Administration, or
   organization permissions are required for this push.
6. Generate the token. If approval is pending, a Valkgardr organization owner
   must approve it under **Organization Settings → Personal access tokens →
   Pending requests**. Owners' own requests are automatically approved.
7. Copy the token directly into the source environment secret described below.
   Do not put it in a file, Git remote, repository variable, or chat.

If `valkgardr` is absent from the resource-owner selector, check your organization
membership and its fine-grained token policy. Rotate the secret before expiration.

[GitHub's token setup guide](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
and [permission reference](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens).

## Store the secret in a protected source environment

1. Open [source environments](https://github.com/KGAudioLab/KGAudioLab.github.io/settings/environments).
2. Create or open **`valkgardr-pages-sync`**.
3. Under **Deployment branches and tags**, select **Selected branches and tags**.
   Add a rule with **Ref type: Branch** and **Name pattern: main**. Do not add
   other branches or tag rules.
4. Under **Environment secrets**, choose **Add secret**. Name it
   **`VALKGARDR_PAGES_SYNC_TOKEN`** and paste the token as its value.
5. Leave required reviewers and wait timers disabled so legitimate automatic
   syncs do not need a human approval each time.

Use an environment secret, not a repository-level secret. A repository-level
secret would also be available to workflows modified on other branches. Do not
keep a repository- or organization-level duplicate of this token in the source.

The workflow exposes this encrypted Actions secret as the `SYNC_TOKEN`
environment variable only in the push step. The environment's main-only rule
prevents modified workflows on other branches from accessing it. A shell variable on your laptop
does not become available on a GitHub-hosted runner.

[GitHub's Actions secrets guide](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets).
See also [GitHub's environment protection guide](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).

## Trigger and access restrictions

- Automatic runs accept only successful runs from GitHub's built-in dynamic
  Pages workflow, identified by its event and internal path, on this source
  repository's `main`. A user-created workflow with the same display name does
  not pass these checks. GitHub may attribute a legitimate Pages publish to the
  user who caused it, so a bot username is not used as the trust check.
- Manual runs require both `github.actor` and `github.triggering_actor` to be
  `Xiaohan-Tian`, and the selected branch must be `main`.
- Reruns of either the sync or the upstream Pages workflow require
  `Xiaohan-Tian` as their triggering actor.
- There are no push, pull-request, schedule, or repository-dispatch triggers.
  The built-in source `GITHUB_TOKEN` has only `contents: read`.

GitHub does not offer a per-user allowlist for the **Run workflow** button.
Another user with write access can request a run, but the sync job will be
**skipped** and will not access the token. Administrators or people who can change
the workflow can change these checks; YAML cannot revoke their repository rights.

For the restriction to remain enforceable, configure the main-only environment
rule above and limit source repository administrator and bypass access to trusted
owners. Protect `main` through **Settings → Rules →
Rulesets** (or branch protection), require pull requests and Code Owner review,
and do not grant other users bypass rights. The included `CODEOWNERS` assigns
`.github/` to `Xiaohan-Tian`; it takes effect only when Code Owner review is
required by the repository rules. Ensure the rules still permit your existing
KGStudio publishing automation to update its generated files. Likewise, target
branch rules must permit the token owner's normal fast-forward push.

[GitHub's manual-run permissions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow),
[rerun behavior](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs),
and [Code Owner protection](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners).

## Activate and verify

1. Add the secret above and merge/push this workflow to the source `main` branch.
2. In the source repository, open **Actions → Sync Valkgardr Pages → Run workflow**,
   select **main**, and run it while signed in as `Xiaohan-Tian`. A manual run
   copies the selected `main` commit, even if it has not finished publishing yet.
3. Confirm that destination `main` contains the same commit and files.
4. After the deployment workflow has been synced, open
   [destination Pages settings](https://github.com/valkgardr/valkgardr.github.io/settings/pages)
   and select **Build and deployment → Source → GitHub Actions**. Do not create
   an additional starter workflow or edit files directly in the destination.
   Keep the KGAudioLab source repository's Pages publishing source unchanged.
5. In the destination, open **Actions → Deploy Valkgardr Pages → Run workflow**,
   select **main**, and run it as `Xiaohan-Tian`. Confirm both **build** and
   **deploy** succeed and verify `https://valkgardr.github.io/`.
6. Subsequent successful source Pages publications trigger the sync; its push to
   destination `main` triggers deployment automatically. A first deployment
   attempt before switching the destination setting may fail; start a new run
   after selecting **GitHub Actions**.

## Custom domain without diverging the mirror

Use the destination's Pages settings to manage `valkgardr.com` after switching
its source to **GitHub Actions**. With Actions publishing, GitHub does not create
a `CNAME` file or commit when you save a custom domain. Do not add a `CNAME` file
to either repository for this configuration.

1. Under the **valkgardr organization → Settings → Pages**, verify ownership of
   `valkgardr.com` by adding the generated TXT record at your DNS provider.
2. Under the **destination repository → Settings → Pages → Custom domain**, enter
   `valkgardr.com` and save.
3. At the authoritative DNS provider (GoDaddy if you use its nameservers), set
   the apex `@` A records to `185.199.108.153`, `185.199.109.153`,
   `185.199.110.153`, and `185.199.111.153`. Set the `www` CNAME record to
   `valkgardr.github.io`. Replace conflicting web-hosting records while retaining
   unrelated records such as email MX and TXT records.
4. Wait for GitHub's DNS check and certificate provisioning, then enable
   **Enforce HTTPS**. Confirm the homepage and `/kgstudio/` and `/instvela/` paths
   work on the custom domain. Start a new destination deployment if necessary.

If a destination-only `CNAME` commit was already created before switching to
Actions, stop and reconcile that commit before the next sync; the sync will not
force-push over it.

[GitHub's custom Pages workflow guide](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages),
[custom-domain setup](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site),
and [organization domain verification](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages).

The workflow depends on the current built-in Pages workflow name and internal
path. If source publishing moves to a custom workflow, update both the trigger
and trust checks together. Live authentication and automatic event delivery must
be verified on GitHub after the secret is configured.
