# Optional PyPI publishing

The repository works from a local install or GitHub clone. PyPI publication is a
separate maintainer action and is not required to use it. No API key is stored.

The workflow follows [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/).
Before publishing:

1. Confirm that `arabic-epub-toolkit` is available on PyPI. If unavailable, choose a
   distribution name you control and update `pyproject.toml` and the environment URL
   in `.github/workflows/publish.yml`.
2. On PyPI, add a pending GitHub publisher with owner `AliAlmarhoun`, repository
   `arabic-epub-toolkit`, workflow `publish.yml`, and environment `pypi`.
3. Create the GitHub environment named `pypi`, restrict it to release tags, and add
   a required reviewer when available for your GitHub plan.
4. Update the version in `pyproject.toml` and `src/arabic_epub_toolkit/__init__.py`
   together. Run tests, build, `twine check`, and EPUBCheck. Confirm CI is green.
5. Create and publish a GitHub release whose tag matches the package version, for
   example `v0.1.0`. The workflow checks the version, tests, builds, checks artifacts,
   and then publishes via OIDC after any configured environment approval.
6. Verify the package on PyPI and install it into a new virtual environment.

Do not publish a release before the publisher setup is complete. The PyPI workflow
does not run on ordinary pushes or pull requests. It requires no saved PyPI token.

The publishing workflow runs only when a GitHub release is published.
