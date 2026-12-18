# Publishing to PyPI

Biblelator is the `biblelator` package on PyPI. It needs `bibleorgsys` (and its Rust packages), so any new version of those that it depends on must be [published first](https://github.com/Freely-Given-org/BibleOrgSys/blob/main/Documentation/Publishing.md).

## Setting up PyPI (once only)

The workflow uses [trusted publishing](https://docs.pypi.org/trusted-publishers/), so there are no passwords or tokens to store.

At <https://pypi.org/manage/project/biblelator/settings/publishing/>, add a GitHub publisher: owner `Freely-Given-org`, repository `Biblelator`, workflow `publish.yml`, and no environment.

## Making a release

PyPI versions can't be replaced once they're uploaded, so test first.

1. Increase the version in `pyproject.toml` (and the minimum `bibleorgsys` version if necessary), then run `uv lock`.
2. Merge to `main`, and check that the **Python Checks** workflow passes. It installs the built package with its dependencies from PyPI, then starts each program.
3. Publish a GitHub release for a tag on `main`. `publish.yml` repeats that test, and stops without uploading if it fails.

To run the same test yourself:

```bash
uv build
uv venv --seed /tmp/biblelatorTest
/tmp/biblelatorTest/bin/python -m pip install dist/*.whl
xvfb-run -a /tmp/biblelatorTest/bin/python -I Tests/smokeTestInstalledPackage.py
```
