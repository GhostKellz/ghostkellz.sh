# Automatic static deployment

A push to `main` runs `.github/workflows/deploy.yml`: locked dependency install,
build, and static packaging. York Animal also runs Astro diagnostics and deployment
failure tests. The workflow publishes only built files and their SHA-256 manifest
to `deploy/static`. Repository writers and workflow editors are trusted deployers.

```mermaid
flowchart LR
    Main[Push to main] --> Build[Locked install and build]
    Build --> Release[Static files and manifest]
    Release --> Poll[Origin timer with read-only key]
    Poll --> Verify[Verify manifest and source ancestry]
    Verify --> Activate[Switch web-root symlink]
    Activate --> HTTPS[HTTPS health checks]
    HTTPS -->|failure| Rollback[Restore prior release]
```

The origin's root-owned controller is installed separately from source at
`/usr/local/sbin/static-site-deploy`; updates to the repository cannot replace it.
No repository build code runs on the origin. Read-only deploy keys and host-key
pins live under `/etc/static-sites/`. Per-site configuration is `sites.json` there.
The service runs once per minute via `static-site.timer`, serializing activation
with a filesystem lock. GitHub Actions uses hosted runners and the repository's
workflow token; no origin SSH credential is supplied to GitHub.

```sh
systemctl status static-site.timer
journalctl -u static-site.service -n 40
systemctl start static-site.service
```

`/var/lib/static-sites/<domain>/deployed` records the successful release commit.
`previous` points to the preceding served directory. Releases live under
`/var/www/.releases/<domain>/`; the existing web root points to the active `site/`
directory. The first migration retains the original directory as `baseline`.
York Animal's manually staged initial artifact is retained as `initial`.

A failed build never updates the deployment branch. A failed integrity or health
check keeps/restores the prior site and leaves a `failed-<release SHA>` marker.
Investigate the journal and candidate before removing that marker and candidate
to retry. The timer continues processing other sites if one site fails.

To pause one domain, create `/var/lib/static-sites/<domain>/paused`. To roll back,
pause first, inspect `previous`, create a sibling symlink to that exact directory,
then rename it over the web-root symlink with `mv -Tf`. Verify HTTPS afterward.
Before resuming, reconcile the deployment branch and `deployed` marker with the
chosen release; otherwise the timer may activate the newer candidate again.

Hashed assets from the preceding site remain available for pages already open in
browsers. GhostKellz's origin-managed WKD policy is preserved if absent from the
release. Other special assets must be committed in `public/`. Existing nginx
vhosts remain unchanged. Retained releases, Git objects, and assets need disk
monitoring and deliberate pruning; this is rollback storage, not offsite backup.

The canonical controller and failure tests are maintained in the York Animal
repository under `deploy/` and `tests/`. Other repositories own their workflow and
`scripts/package-site.py`. Dependency updates and site content changes remain
separate from automation.
