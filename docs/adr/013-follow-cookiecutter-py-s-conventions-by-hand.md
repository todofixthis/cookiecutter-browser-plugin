---
status: Accepted
date: 2026-12-12
scope: [.github/, AGENTS.md, cookiecutter.json, docs/adr/, hooks/, infra/, pyproject.toml, renovate.json, test/, "{{ cookiecutter.github_project_name }}/"]
summary: Treat todofixthis/cookiecutter-py as the reference for every shared convention, meaning all but the generated project's own language and build tool and, until this repository moves to copier, conventions that depend on copier, and align this repository with it by hand, however large the refactor, when the maintainer asks, unless an ADR here records why not; an agent names a gap to the maintainer rather than fixing it unasked; no template of templates or shared base generates both.
revisit-when: A project is generated from this template; this template moves to copier; cookiecutter-py's drift audit finds unported conventions piling up faster than they are ported.
---

# 013: Follow cookiecutter-py's Conventions by Hand

## Context

todofixthis has two project templates. [cookiecutter-py][] is a copier
template for Python projects. Six projects are generated from it, and
Renovate's copier manager carries each of its releases to them. This
repository is a cookiecutter template for browser extensions, and no project
uses it yet. Both repositories' own tooling, their harness, is Python.

Many conventions aren't about the generated project's language: CI's `gate`,
Renovate's configuration, the ADR and agent workflow, GitHub settings
through the todofixthis Terraform module, commit and branch practice, and
the harness itself. cookiecutter-py settles them first, because its projects
exist. This repository picks them up later, if at all. On 2026-12-12 it
still used cookiecutter where cookiecutter-py had moved to copier, and had
only now adopted the module ([ADR 012][]). Several ADRs here cite
cookiecutter-py, but nothing told an agent in either repository to follow
the other, or to flag a change for it.

## Options

### Option 1: Do nothing

**Pros:** No process.
**Cons:** The templates drift apart, and each convention is decided twice.
**Risks:** This template is first used with conventions cookiecutter-py has
long replaced.

### Option 2: Follow cookiecutter-py by hand (Accepted)

cookiecutter-py is the reference for every shared convention, meaning all but
those of the generated project's own language and build tool, and those that
depend on copier until this repository moves to it. This repository aligns
with it by hand when the maintainer asks, however large the refactor, unless
an ADR here records why a convention differs. Both repositories' `AGENTS.md`
say how they relate.

**Pros:** Each convention is decided once, where it has users.
**Cons:** Every shared change is made twice, and this repository lags until
someone ports it.
**Risks:** A port is forgotten. The drift audit that would catch one isn't
built yet.

### Option 3: A template of templates

A shared base generates or updates both templates, so a shared convention is
written once.

**Pros:** One copy of each shared convention, and no forgotten ports.
**Cons:** A third repository and a generation step for two templates, one of
them unused, built on two tools, copier and cookiecutter.
**Risks:** The base's abstractions fit the conventions known today and bend
around the next ones.

## Decision

Option 2. Option 3's cost buys nothing until this template has users, and
its shape would be guessed from two templates that don't yet share a tool.
Option 1 decides each convention twice.

A lag is acceptable while nothing is generated from this template, so an
unported convention is a known gap, not a fault. An agent that meets one
names it to the maintainer, who decides when to port it; aligning refactors,
however large, are in scope once asked for. Two things keep a port from
being forgotten. A cookiecutter-py pull request that changes a shared
convention says whether this repository needs the same change, which the
maintainer reads when merging it. And cookiecutter-py's backlog item for a
drift-audit skill covers this repository, which would find what slipped.

## Consequences

- `AGENTS.md` here tells an agent to check how cookiecutter-py does a shared
  convention before adding or changing one here, and to follow it. Where it
  can't read cookiecutter-py, it stops and asks rather than inventing one.
- cookiecutter-py's `AGENTS.md` has the matching instruction for its pull
  requests, and says what to write when the agent can't read this
  repository.
- The direction is one way. Where this repository decides a shared
  convention first, the agent names it to the maintainer as a candidate for
  cookiecutter-py; nothing ports it automatically.
- A cookiecutter-py convention that depends on copier, such as its
  first-copy-only project rules or its template-owned file list, is part of
  the copier gap: an agent names it rather than imitating it under
  cookiecutter.
- Moving this repository from cookiecutter to copier, as cookiecutter-py did,
  is in scope when the maintainer asks for it.

[ADR 012]: 012-manage-this-repository-s-github-settings-with-the-terraform-module.md
[cookiecutter-py]: https://github.com/todofixthis/cookiecutter-py
