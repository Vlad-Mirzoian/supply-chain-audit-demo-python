# acme-invoices-api — supply-chain gate demo for Python

Demo repository for [ssca](https://github.com/Vlad-Mirzoian/supply-chain-audit),
the software supply-chain auditing suite. It is the Python counterpart of
[supply-chain-audit-demo-npm](https://github.com/Vlad-Mirzoian/supply-chain-audit-demo-npm),
which shows npm. **ACME and its invoice service are fictional.** The application
is a small Flask service with a lockfile of uv; what matters is its CI pipeline,
which runs ssca as a supply-chain gate on every push and pull request.

> **Do not install or merge the scenario branches.** They reference a
> vulnerable YAML parser, a malicious package that imitated `requests` and was
> removed from PyPI, and a lockfile with a download address outside PyPI (a
> reserved `.example` name). The pipeline never installs them: the build job
> runs only after the audit has passed.

## Pipeline

[`.github/workflows/supply-chain.yml`](.github/workflows/supply-chain.yml),
every action pinned to a commit:

1. **audit** — installs a pinned ssca release (checksum verified), audits the
   CI configuration (`ssca ci-audit`) and runs the supply-chain audit with the
   project policy [`.ssca/policy.yaml`](.ssca/policy.yaml)
   (`ssca scan`). The SARIF report goes to code scanning, the evidence bundle
   (reports, SBOMs, manifest) is kept as a workflow artifact.
2. **build** — only if the audit passed: installs uv with a pinned hash, installs
   the locked dependencies from wheels (no `setup.py` is run), builds the wheel of
   the service and a signed SLSA build provenance for it.
3. **release-gate** — verifies the signature and provenance of the built wheel
   with `ssca verify-artifact` before it may be released.

The ssca data snapshot is kept in the Actions cache between runs.

The policy extends the built-in policy of ssca (`extends: builtin`) and only
switches on reachability. Every rule named below is a built-in one.

## GitLab

The same repository, with the same branches and commits, is published on
GitLab.com as
[supply-chain-audit-demo-python](https://gitlab.com/Vlad-Mirzoian/supply-chain-audit-demo-python).
[`.gitlab-ci.yml`](.gitlab-ci.yml) runs the three jobs of the GitHub workflow on
GitLab.com runners, every image pinned to a digest:

1. **audit** — the same `ssca ci-audit` and `ssca scan` with the project policy;
   the reports, SBOMs and the evidence bundle are kept as job artifacts, the data
   snapshot in the GitLab cache.
2. **build** — only if the audit passed: the same installation with uv, the wheel
   and its keyless signing with Sigstore (`cosign sign-blob` with the GitLab ID
   token): the certificate names this project and its CI file.
3. **release-gate** — `ssca verify-artifact --repo` with the path of this project
   accepts the wheel only when it was signed by a pipeline of this project.

There the scenario branches are opened as merge requests. CI/CD variables (not
protected, so that merge request pipelines read them): `SSCA_URL`, a release
of ssca, and `SSCA_SHA256`, its checksum.

## Scenarios

`main` is the clean service and passes. Each scenario branch adds one realistic
supply-chain attack or mistake and is opened as a pull request (on GitLab a
merge request) against `main`:

| Branch | Change in the pull request | Expected decision |
|---|---|---|
| `main` | — | **PASS** |
| `p1-critical-reachable-cve` | downgrade PyYAML to 5.1 for old tariff files | **FAIL**: `critical-reachable-cve` (GHSA-8q59-q68h-6hv4 and two more, code execution through a YAML file, reachable from `src/`) |
| `p2-malicious-typosquat` | add `requests`, misspelt as `requesr` | **FAIL**: `known-malicious` (MAL-2024-12338), `band-critical`; the name is also reported as an imitation of `requests` |
| `p3-tampered-lockfile` | replace the download addresses and the hashes of `itsdangerous` 2.2.0 (wheel and source archive) in `uv.lock`; `pyproject.toml` is unchanged | **FAIL**: `integrity-failure` (none of the hashes is one that PyPI publishes for this release) |

The scenarios refer to real packages only to show how the policy reacts to
facts recorded in public data. `requesr` 2.32.3 was published in December 2024
with the name, one letter changed, and the version number of `requests`;
importing it started an infostealer. It was removed from PyPI and is listed in
OSV as MAL-2024-12338. The release of `itsdangerous` named in p3 is not affected:
only the lockfile entry of the branch is changed.

The decisions above were obtained with ssca 1.3.0 on the data of 20
December 2026. The scores
of individual components can change over time as advisories and registry data
change.

## Run locally

    ssca scan --policy .ssca/policy.yaml --out ssca-out .

## Repository variables

The workflow downloads ssca from the URL in the repository variable
`SSCA_RELEASE_URL` and checks it against `SSCA_RELEASE_SHA256`.
