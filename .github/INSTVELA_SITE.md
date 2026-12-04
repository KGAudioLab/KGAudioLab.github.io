# Publishing instvela.com

The publication chain is:

KGAudioLab Pages → Sync Valkgardr Pages → Deploy Valkgardr Pages →
Sync InstVELA Site → Deploy InstVELA Pages.

## Where the workflows run

All workflow sources are maintained in `KGAudioLab/KGAudioLab.github.io` and
copied to the homepage mirror by the existing full-repository sync.

- `sync-instvela-site.yml` runs only in `valkgardr/valkgardr.github.io`, after
  **Deploy Valkgardr Pages** succeeds on `main`. It checks out that publication's
  exact commit. Manual runs and reruns require `Xiaohan-Tian`.
- `deploy-instvela-pages.yml` runs only in `valkgardr/instvela-site`, on a push to
  `main` or a manual run by `Xiaohan-Tian`. Deployment uses that repository's
  built-in `GITHUB_TOKEN`, with Pages/OIDC permissions in the deploy job.

## What is copied

The standalone repository contains the unchanged compiled `instvela/` folder,
a copy of its `index.html` at the root, its dedicated Pages workflow and packaging
script, Code Owners, a generated README, and `.instvela-source.json` identifying
the source publication. The lab homepage and KGStudio are not exported. The
original `kgstudio/`, `instvela/`, and demo GIF are not modified.

The root HTML displays the app at `instvela.com/`. Keeping the compiled folder
preserves `/instvela/` asset, worker, configuration, and WASM paths. The Pages
packaging script also adjusts these URLs in temporary copies for the default
project preview path `/instvela-site/`; the committed app files stay unchanged.

The first sync creates `main` in an empty repository. Subsequent syncs commit only
when exported files change, including removal of obsolete assets. An unchanged
app does not create a commit or trigger a deployment just because the homepage
changed. Old source publications cannot overwrite newer exports. Manual target
commits and unrelated existing repository contents cause the sync to stop for
reconciliation. Pushes are never forced.

## One-time credentials in the Valkgardr homepage repo

This secret belongs in **valkgardr/valkgardr.github.io**, because that repository
runs the new sync. Its settings and secrets are independent from KGAudioLab's
existing `valkgardr-pages-sync` environment.

1. In your personal GitHub settings, create a **fine-grained personal access
   token**, with **Resource owner: valkgardr** and access to only **instvela-site**.
2. Grant **Contents: Read and write** and **Workflows: Read and write**. Metadata
   read access is automatic. Other permissions are not required. Choose an
   expiration and approve the organization request if necessary.
3. In [Valkgardr homepage environments](https://github.com/valkgardr/valkgardr.github.io/settings/environments),
   create **instvela-pages-sync**.
4. Set **Deployment branches and tags → Selected branches and tags**. Add only
   **Ref type: Branch → Name pattern: main**.
5. Under **Environment secrets**, add **INSTVELA_PAGES_SYNC_TOKEN**, containing
   that token. Do not create a repository-level duplicate. Leave required
   reviewers disabled for automatic operation.

The workflow exposes this secret as `SYNC_TOKEN` only during the export step.
Do not store the token in source code, Git remotes, or plaintext variables.
Keep the homepage's main-branch Code Owner protections and trusted bypass rules
in place, as described in [the homepage sync guide](PAGES_SYNC.md).

## Activate and test

1. Push these changes to KGAudioLab's `main`. Its existing publication and sync
   copy the workflows to Valkgardr. After the homepage deployment, the new
   **Sync InstVELA Site** workflow runs automatically.
2. If credentials were added afterward, open [Sync InstVELA Site](https://github.com/valkgardr/valkgardr.github.io/actions/workflows/sync-instvela-site.yml),
   choose **Run workflow → main**, and run it as **Xiaohan-Tian**.
3. Confirm that [instvela-site](https://github.com/valkgardr/instvela-site) receives
   its first generated commit and files.
4. In [InstVELA Pages settings](https://github.com/valkgardr/instvela-site/settings/pages),
   select **Source → GitHub Actions**. Do not add a starter workflow or commit
   files directly in this generated repository.
5. Open [Deploy InstVELA Pages](https://github.com/valkgardr/instvela-site/actions/workflows/deploy-instvela-pages.yml),
   run it on **main** as **Xiaohan-Tian**, and confirm build and deploy succeed.
   An automatic first deployment before Pages is enabled may fail; start a new
   run after configuring Pages.

## Custom domain

Verify **instvela.com** in **valkgardr organization → Settings → Pages**, using
GitHub's generated TXT record at the domain's DNS provider. Then set the
**instvela-site repository → Settings → Pages → Custom domain** to `instvela.com`.
Do not add a `CNAME` file; this site publishes through GitHub Actions.
After saving the custom domain, run **Deploy InstVELA Pages** again on `main`.
This rebuilds the temporary asset URLs for the root domain instead of the old
project-preview prefix. Repeat this deployment if the custom domain changes.

At the authoritative DNS provider, set `@` A records to `185.199.108.153`,
`185.199.109.153`, `185.199.110.153`, and `185.199.111.153`, and set the `www`
CNAME to **valkgardr.github.io**. Preserve unrelated email and verification
records. After DNS validation and certificate provisioning, enable **Enforce
HTTPS** and check `https://instvela.com/`.

[GitHub custom workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages),
[environment protection](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments),
and [custom domains](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site).

## Local verification

Run `python3 -m unittest discover -s .github/tests -v` and validate workflows with
`actionlint`. Tests cover initial and repeated exports, content updates and
deletions, stale-publication protection, preservation of manual target commits,
missing credentials, and root-domain/project-preview packaging.
