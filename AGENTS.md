## Getting Started

Before writing code, check `docs/adr/INDEX.md` for prior decisions (don't re-litigate).

## Architecture Decision Records

When making significant decisions — choosing between libraries, patterns, tools, or conventions — you **must** write an ADR before implementing the decision. Use the `phx:writing-adrs` skill for the format and conventions. ADRs live in `docs/adr/`. Before writing, run `ls docs/adr/` to find the highest existing number and increment it.

## Commands

```bash
uv run autohooks activate --mode=pythonpath   # install pre-commit hook (once per clone)
uv run git commit                             # always use instead of git commit (runs autohooks)
uv sync --group=dev                           # sync deps after pulling
uv run pytest                                 # bake the template and validate the output
uv run mypy hooks test                        # type check
uv run ruff check hooks test                  # lint
```

`hooks`/`test` are named explicitly to keep `ruff`/`mypy` scoped to this repo's own Python tooling. Unlike cookiecutter-py, the templated project here has no `pyproject.toml` for a bare `ruff check`/`mypy` to trip over (it ships `package.json` instead), so this scoping is a speed/clarity choice rather than a workaround for a parsing crash — confirm this still holds once the templated tree exists.

Validate this repo's and the template's Renovate configs at the version CI pins (needs a Node version Renovate's `engines` field accepts; npm's `deprecated` warnings on a first run come from Renovate's own dependencies):

```bash
v=$(awk '/RENOVATE_VERSION:/ {print $2}' .github/workflows/generate-and-validate.yml) && test -n "$v" && timeout 600 npx --yes --package "renovate@$v" -- renovate-config-validator --strict && timeout 600 npx --yes --package "renovate@$v" -- renovate-config-validator --strict --no-global '{{ cookiecutter.github_project_name }}/renovate.json'
```

**In a worktree:** the shell can silently reset to the main checkout, so always prefix state-mutating commands (`uv add`/`sync`/`run`) with `cd <worktree> &&` to ensure they hit the worktree.

## Architecture

This repo is a [cookiecutter](https://cookiecutter.readthedocs.io/) template, not a package in its own right:

- `cookiecutter.json` / `hooks/pre_prompt.py` / `hooks/post_gen_project.py` — the prompts a user answers, a pre-prompt hook that fills in `this_year` before prompting starts, and a post-gen hook that restores symlinks cookiecutter's own copy step would otherwise dereference into independent files.
- `{{ cookiecutter.github_project_name }}/` — the templated browser-extension project. Everything a generated project ships (its own `package.json`, CI, docs, agent infra) lives here, separate from this repo's own dev tooling below.
- `infra/github/` — this repo's own GitHub settings (see GitHub Settings). Generated projects get none.
- `test/` — bakes the template with default answers and asserts the output is well-formed (no leftover Jinja markers, valid `package.json`, etc.). This is this repo's only test suite; there's no source package of its own to unit-test. It bakes the files git tracks, with their uncommitted edits, so `git add` a new, renamed or moved template file before running it: until staged, it silently drops out of the bake. Untracked and gitignored files never reach it.

`.github/workflows/generate-and-validate.yml` is this repo's only workflow: a job's `needs` can't reach another workflow, so every job `gate` checks lives there, and `test/` fails if a second workflow appears (ADR 012). Its `generate` job goes further than `test/`: it bakes a real project and runs *that project's own* lint/type-check/unit-test/build(-both-targets)/e2e/docs-build commands, so a template change that breaks what it generates fails CI even if `test/`'s lighter checks pass. Never give a job this workflow's `gate` needs a matrix (ADR 012); the template's own `build.yml` is ADR 010's.

## Docstrings

Google/Napoleon format (`Args:`, `Returns:`, `Note:`) — not Sphinx `:param:` style. Applies to this repo's own Python code (`hooks`/`test`); the templated project's own TypeScript conventions live in its own `AGENTS.md`.

## Tests

Every test function has a one-line docstring stating the behaviour it verifies.

## Code Comments

Place comments on the line preceding the code they document, not as trailing comments.

## Language and Style

- NZ English; incorporate Te Reo Māori where natural (e.g. "mahi", "kaupapa")
- Use "Initialises" not "Initializes"

### Writing for coding agents

- Do not document information that already exists in the coding agent's training data or could be easily discovered by reading the code.
- Do not list individual files; list high-level directories so the agent knows where to look.
- Aim for concise style that optimises token count without sacrificing clarity.

## Alignment with cookiecutter-py

todofixthis/cookiecutter-py is the reference template (ADR 013). Every convention is shared except those of the generated project's own language and build tool (TypeScript, WXT, pnpm here) and, until this repo moves to copier, those that depend on copier, which are part of that gap: name them rather than imitate them under cookiecutter. The rest are shared: CI's `gate`, Renovate config, the ADR and agent workflow, GitHub settings, commit and branch practice, and this repo's own Python harness all count. Before adding or changing a shared convention, check how cookiecutter-py does it and follow it, unless an ADR here records why not. If you can't read cookiecutter-py, stop and ask rather than inventing a convention.

This repo lags while nothing is generated from it. A gap from cookiecutter-py you meet is expected: name it to the maintainer, never fix it unasked. Aligning refactors, however large (moving to copier included), are in scope once the maintainer asks. Where this repo settles a shared convention first, name it to the maintainer as a candidate for cookiecutter-py.

## Branches

- `develop` — the default branch, which cookiecutter bakes from; open every PR against it
- `main` — advanced from `develop` only when the maintainer asks; this repo has no release process, so nothing else reads it (ADR 012)
- Feature branches off `develop` for all new work

To promote, open a `develop` → `main` PR and leave the merge to the maintainer. Once it merges, `trunk-main`'s strict check blocks the next promotion until `develop` contains `main`, so run `git fetch origin && git push origin origin/main:develop`. That push is a fast-forward through the maintainer's Admin bypass, bringing in nothing that hasn't already merged through a PR, and GitHub lists the rules it bypassed. If git rejects it as a non-fast-forward, or the push is refused, hand the back-merge to the maintainer. A promotion PR blocked as out of date means a back-merge was missed: run it, never GitHub's "Update branch".

## GitHub Settings

`infra/github/` manages this repo's GitHub settings through the todofixthis Terraform module (ADR 012). Never change them any other way — the UI, `gh repo edit`, `gh api` — since the next apply reverts it. A setting the module has no input for is a change to the module in todofixthis/terraform-github-repository, never a raw resource beside the `module` block here: stop and ask. The one exception is `trunk-main`'s `require_extra_approval_for_unattributed_changes`, which the provider can't manage: the maintainer restores it in the UI if it's ever lost (ADR 012).

State lives only on the maintainer's machine (`infra/github/terraform.tfstate`, gitignored), and CI neither plans nor validates this root. Never run `terraform apply` or `terraform import`: the maintainer applies after an infra PR merges, from an up-to-date `develop`. After changing a file there, run `terraform fmt -check -recursive infra` and `terraform -chdir=infra/github init -input=false -backend=false && terraform -chdir=infra/github validate`, and fix any failure your change caused. If terraform isn't installed, say so and hand the PR to the maintainer as below.

Every PR changing `infra/github/`, Renovate's module and provider PRs included, needs a plan of the PR's own head before it merges. Renovate's weekly lock-file maintenance PR is the exception: it automerges and needs none (ADR 012). Only the maintainer's primary checkout holds `infra/github/terraform.tfstate`; a worktree or another clone never does, so never copy it. If you're in that checkout and the maintainer has asked you to plan, run `gh pr checkout <n>`, then `terraform -chdir=infra/github init -input=false && terraform -chdir=infra/github plan -input=false`, report what it changes, and `git switch develop` afterwards. Otherwise tell the maintainer the PR needs a local plan, run with those three commands. Either way, leave the merge to the maintainer.

A module bump is Renovate's PR here. Check its plan against the module release's notes. If a plain `init` only rewrites `.terraform.lock.hcl`, commit that. If the notes say the provider constraint moved, or a plain `init` fails on the locked provider version, fix it on the bump PR: raise the `version` in `infra/github/main.tf` to match where it moved to a new major, then run `terraform -chdir=infra/github init -input=false -backend=false -upgrade && terraform -chdir=infra/github providers lock -platform=darwin_amd64 -platform=darwin_arm64 -platform=linux_amd64 -platform=linux_arm64`, which needs no state, and commit the lock.

## Git Worktrees

Use the `using-git-worktrees` skill; it creates worktrees via the native `EnterWorktree` tool under `.claude/worktrees/` (gitignored). Don't hand-roll `git worktree add` when the native tool is available. Keep `.claude/` a real directory — the native tool refuses to run if `.claude` itself is a symlink.

After creating a worktree, install its pre-commit hook (see the autohooks activate command in Commands). A fresh worktree has no per-worktree hooks directory, so create it first:

```bash
mkdir -p "$(git rev-parse --git-dir)/hooks"
```
