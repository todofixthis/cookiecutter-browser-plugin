---
status: Accepted
date: 2026-12-12
scope: [.github/workflows/, .gitignore, AGENTS.md, infra/, renovate.json, test/test_bake.py]
summary: Provision this repository's GitHub settings through the todofixthis Terraform module from infra/github/, planned and applied by the maintainer by hand with local state and never changed outside Terraform, which moves it from trunk-based work on main to develop/main with develop the default branch; this repository's CI is one workflow whose gate job, the only required check, needs every other job, none of them a matrix, and passes only when each succeeded, not also on skipped as the module's own gate does.
revisit-when: A second person or machine needs to plan or apply; a change to infra/github/ other than Renovate's lock-file maintenance merges without a plan; the module gains a main-only shape for a public repository.
---

# 012: Manage This Repository's GitHub Settings with the Terraform Module

## Context

Most todofixthis public repositories take their GitHub settings from the
[todofixthis Terraform module][module], which puts every repository it manages
on `develop` and `main` and has no main-only shape ([module ADR 008][]). Of
the active public repositories, config-claude-code-cloud is hand-made on
`main` alone, since a workflow in another repository pushes to it directly,
which a pull-request ruleset would block, and purrductivity is to be adopted after this one. This
repository ships the `gate` job that generated projects adopt for the module
([ADR 010][]). Its own settings were still hand-made, and on 2026-12-12 they
differed from the module's:

- [`AGENTS.md`][] kept this repository trunk-based, working on `main` alone,
  because it has no release or versioning process. `main` was the default
  branch, and there was no `develop`.
- One `default` ruleset covered the default branch and `main`. It required a
  pull request, allowing merge, squash and rebase (though the repository
  itself allowed merge commits only), and the checks `test`,
  `type-check` and `generate`, not strict. It didn't require resolved
  threads, and nothing could bypass it.
- There was no tag ruleset, and Dependabot alerts were off.
- CI ran in two workflows, `ci.yml` and `generate-and-validate.yml`, with no
  `gate` job, which both module rulesets require.

`cookiecutter gh:todofixthis/cookiecutter-browser-plugin` bakes from the
default branch.

## Options

### Option 1: Do nothing

Keep the hand-made settings and the trunk-based branch.

**Pros:** No `main` to promote to, and one branch to think about.
**Cons:** The repository that ships the generated projects' `gate` doesn't
follow the standard they adopt, and nothing detects drift in its settings.
**Risks:** A setting changed in the UI, or lost, is noticed only when
something breaks.

### Option 2: Adopt the module, moving to `develop` and `main` (Accepted)

`infra/github/` calls the module by tag. The adoption imports the repository
and the `default` ruleset, and creates `develop` from `main`. CI becomes one
workflow with a `gate` job.

**Pros:** The same settings, branch model and plan-by-hand flow as the
module's other repositories.
**Cons:** `main` has no reader here. A promotion from `develop` is a pull
request for nobody, followed by a back-merge.
**Risks:** `main` falls far behind `develop` and someone reads it as current.

### Option 3: Add a main-only shape to the module

**Pros:** This repository keeps its trunk-based flow under Terraform.
**Cons:** A second ruleset shape in the module, tested and documented, used
by one repository, against module ADR 008.
**Risks:** None beyond the cost.

## Decision

Option 2. Option 3 pays for a module feature that one repository would use,
and that reverses a decision the module made for every public repository.
Option 1 leaves the template outside the standard it ships. The cost of
Option 2 is a `main` branch with no reader, which costs nothing until someone
promotes to it.

Two choices follow from the module:

- **The hand-made ruleset becomes `trunk-main`, not `trunk-develop`.** The
  module's README imports a ruleset covering both trunks as `trunk-develop`.
  Here `main` is the branch the ruleset already protects, and importing it as
  `trunk-main` keeps `main` protected throughout the apply, while
  `trunk-develop` starts on a branch the same apply creates.
- **CI is one workflow.** A job's `needs` reaches only jobs in the same
  workflow, so `gate` has to sit beside every job it checks. It passes only
  when every job succeeded. That is stricter than the module's own `gate`,
  which also passes on `skipped`, because no job here is conditional, so a
  skip means something failed. No job it needs is a matrix: on the module
  repository, `needs` reported a matrix leg cancelled before it got a runner
  as `success` or `skipped` ([module ADR 010][]). Failing on `skipped` covers
  the second, but not the first.

## Consequences

- The adoption's apply pushes a local `develop`, which the maintainer
  branches from `main` first, and makes it the default branch. It rewrites `default` into `trunk-main`, which covers `main` alone,
  allows merge commits only, requires resolved threads and requires a strict
  `gate`. It creates `trunk-develop`, which the Admin role can bypass, and
  `tags-release`, and turns Dependabot alerts on.
- `cookiecutter gh:todofixthis/cookiecutter-browser-plugin` now bakes from
  `develop`. That is the same content `main` held, since `main` stops moving.
- `main` advances only when the maintainer asks for a promotion. Because
  `trunk-main` is strict, each promotion then needs `develop` brought up to
  `main`: a fast-forward push of `origin/main` to `develop` through the Admin
  bypass. `AGENTS.md` gives the steps.
- Renovate now opens its pull requests against `develop`. Its Terraform
  manager covers `infra/github/`, so module and provider updates arrive as
  pull requests, each needing a plan before it merges. Weekly lock-file
  maintenance automerges ([ADR 008][]) and now also refreshes
  `.terraform.lock.hcl` without a plan, as [cookiecutter-py ADR 025][]
  accepts for generated projects. A rule disables provider majors, which
  arrive with a module release instead.
- State lives on the maintainer's machine (`infra/github/terraform.tfstate`,
  gitignored), and CI neither plans nor validates `infra/`. The maintainer
  plans by hand before an infra pull request merges, and applies from
  `develop` after it merges.
- The README's two CI badges become one, and [`test_bake.py`][] now checks
  that this repository's `gate` needs every other job and that CI is one
  workflow.
- After the first apply, check that `trunk-main` keeps
  `require_extra_approval_for_unattributed_changes`. The hand-made ruleset
  set it, and the provider can't manage it, so the plan didn't show it. Every
  branch ruleset on cookiecutter-py and terraform-github-repository has it on,
  including ones the module created. If it is gone, restoring it in the UI is
  the one setting changed outside Terraform, since no apply touches it.
- `infra/github/imports.tf` exists only for the adoption, and a follow-up
  pull request removes it.

[ADR 008]: 008-refresh-lock-files-with-renovate.md
[ADR 010]: 010-aggregate-generated-ci-into-a-single-gate-job.md
[`AGENTS.md`]: ../../AGENTS.md
[cookiecutter-py ADR 025]: https://github.com/todofixthis/cookiecutter-py/blob/develop/docs/adr/025-ship-github-settings-as-terraform-planned-by-hand.md
[module]: https://github.com/todofixthis/terraform-github-repository
[module ADR 008]: https://github.com/todofixthis/terraform-github-repository/blob/main/docs/adr/008-share-the-github-repo-standard-as-a-versioned-module-with-rulesets-on-public-repos-only.md
[module ADR 010]: https://github.com/todofixthis/terraform-github-repository/blob/main/docs/adr/010-keep-ci-matrix-free-and-pass-gate-only-on-success-or-skipped.md
[`test_bake.py`]: ../../test/test_bake.py
