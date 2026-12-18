"""Bakes the template with default answers and checks the output is well-formed."""

import json
import re
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml
from cookiecutter.main import cookiecutter

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent

# Anything of this shape surviving in a baked file means cookiecutter's Jinja
# pass missed it — the whole point of baking is that none of this remains.
RE_UNRENDERED_JINJA = re.compile(r"\{\{.*cookiecutter[^}]*\}\}")

# Binary/generated files a text scan for unrendered Jinja shouldn't open.
SKIP_SUFFIXES = {".png", ".ico"}


def export_tracked_files(repo: Path, export: Path) -> None:
    """Copies the files git tracks in ``repo``, as they stand on disk, to ``export``.

    Because the template has a pre-prompt hook, cookiecutter copies the
    whole template directory before baking, untracked and gitignored files
    included, and a dangling symlink among them (a venv made on another
    machine) aborts the copy. Baking from this export instead sees only what
    git tracks, as CI's clean checkout does, while uncommitted edits to
    tracked files still reach the bake. A new file bakes once it is staged.

    Args:
        repo: The root of the git checkout to export.
        export: An existing directory to copy the tracked files into.
    """
    listing = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--deduplicate"],
        capture_output=True,
        check=True,
        cwd=repo,
    ).stdout.decode()
    for name in filter(None, listing.split("\0")):
        source = repo / name
        # Skip a tracked file deleted from the working tree but not yet
        # staged. is_symlink() comes first because exists() follows a link.
        if not source.is_symlink() and not source.exists():
            continue
        target = export / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_symlink():
            target.symlink_to(source.readlink())
        else:
            shutil.copy2(source, target)


@pytest.fixture(scope="session")
def template_source(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Exports this checkout's tracked files for cookiecutter to bake."""
    export = tmp_path_factory.mktemp("template")
    export_tracked_files(TEMPLATE_ROOT, export)
    return export


@pytest.fixture
def baked_project(template_source: Path, tmp_path: Path) -> Iterator[Path]:
    """Bakes the template with its default answers into a temp directory."""
    output_dir = cookiecutter(
        str(template_source),
        no_input=True,
        output_dir=str(tmp_path),
    )
    yield Path(output_dir)


def test_export_copies_only_tracked_files(tmp_path: Path) -> None:
    """The export holds tracked edits and links, not untracked or deleted files."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], check=True, cwd=repo)
    (repo / "tracked.txt").write_text("staged", encoding="utf-8")
    (repo / "deleted.txt").write_text("staged", encoding="utf-8")
    (repo / "link.txt").symlink_to("tracked.txt")
    subprocess.run(["git", "add", "."], check=True, cwd=repo)
    (repo / "tracked.txt").write_text("edited", encoding="utf-8")
    (repo / "deleted.txt").unlink()
    (repo / ".venv.broken" / "bin").mkdir(parents=True)
    (repo / ".venv.broken" / "bin" / "python").symlink_to("/nonexistent")
    export = tmp_path / "export"
    export.mkdir()

    export_tracked_files(repo, export)

    assert sorted(path.name for path in export.iterdir()) == ["link.txt", "tracked.txt"]
    assert (export / "tracked.txt").read_text(encoding="utf-8") == "edited"
    assert (export / "link.txt").readlink() == Path("tracked.txt")


def test_bakes_without_error(baked_project: Path) -> None:
    """The template renders into a directory that actually exists."""
    assert baked_project.is_dir()


def test_leaves_no_unrendered_jinja(baked_project: Path) -> None:
    """No `{{ cookiecutter.* }}` markers survive rendering in any generated file."""
    offenders = [
        str(path.relative_to(baked_project))
        for path in baked_project.rglob("*")
        if path.is_file()
        and path.suffix not in SKIP_SUFFIXES
        and not path.is_symlink()
        and RE_UNRENDERED_JINJA.search(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_generates_valid_package_json(baked_project: Path) -> None:
    """The generated project's package.json parses and names the extension."""
    with (baked_project / "package.json").open(encoding="utf-8") as f_in:
        data = json.load(f_in)
    assert data["name"] == "my-browser-plugin"
    assert data["private"] is True


def test_generates_expected_entrypoints_layout(baked_project: Path) -> None:
    """The generated project's placeholder entrypoints both exist."""
    assert (baked_project / "entrypoints" / "background.ts").is_file()
    assert (baked_project / "entrypoints" / "popup" / "index.html").is_file()
    assert (baked_project / "entrypoints" / "popup" / "main.ts").is_file()


def test_generates_licence(baked_project: Path) -> None:
    """The generated project ships an MIT licence file."""
    licence_text = (baked_project / "LICENCE.txt").read_text(encoding="utf-8")
    assert "MIT" in licence_text


def test_generates_readme(baked_project: Path) -> None:
    """The generated project ships its own README, distinct from AGENTS.md."""
    readme_text = (baked_project / "README.md").read_text(encoding="utf-8")
    assert "My Browser Plugin" in readme_text


def test_claude_md_stays_a_symlink(baked_project: Path) -> None:
    """CLAUDE.md survives baking as a real symlink to AGENTS.md, not a copy.

    cookiecutter's own file-copy mechanism dereferences symlinks in the
    template into independent copies; hooks/post_gen_project.py restores
    this one so AGENTS.md stays the single canonical source.
    """
    claude_md = baked_project / "CLAUDE.md"
    assert claude_md.is_symlink()
    assert claude_md.readlink() == Path("AGENTS.md")


def test_claude_skills_stays_a_symlink(baked_project: Path) -> None:
    """.claude/skills survives baking as a real symlink into .agents/skills."""
    claude_skills = baked_project / ".claude" / "skills"
    assert claude_skills.is_symlink()
    assert claude_skills.readlink() == Path("..") / ".agents" / "skills"


def test_claude_rules_stays_a_symlink(baked_project: Path) -> None:
    """.claude/rules survives baking as a real symlink into .agents/rules."""
    claude_rules = baked_project / ".claude" / "rules"
    assert claude_rules.is_symlink()
    assert claude_rules.readlink() == Path("..") / ".agents" / "rules"


def test_renovate_maintains_lock_file(baked_project: Path) -> None:
    """Renovate refreshes pnpm-lock.yaml and merges it once CI passes."""
    with (baked_project / "renovate.json").open(encoding="utf-8") as f_in:
        config = json.load(f_in)
    assert config["lockFileMaintenance"]["enabled"] is True
    assert config["lockFileMaintenance"]["automerge"] is True


def test_renovate_waits_for_releases_to_age(baked_project: Path) -> None:
    """Renovate raises an npm update only once the release is 3 days old."""
    with (baked_project / "renovate.json").open(encoding="utf-8") as f_in:
        config = json.load(f_in)
    assert "security:minimumReleaseAgeNpm" in config["extends"]


def test_pnpm_waits_for_releases_to_age(baked_project: Path) -> None:
    """pnpm resolves and installs only releases at least 3 days old."""
    text = (baked_project / "pnpm-workspace.yaml").read_text(encoding="utf-8")
    match = re.search(r"^minimumReleaseAge: (\d+)$", text, re.MULTILINE)
    assert match is not None
    # pnpm counts minutes
    assert int(match.group(1)) == 3 * 24 * 60
    assert re.search(r"^minimumReleaseAgeStrict: true$", text, re.MULTILINE)


def load_ci_jobs(project: Path) -> dict[str, dict[str, Any]]:
    """Parses the baked ``build.yml`` and returns its jobs by name."""
    workflow = yaml.safe_load(
        (project / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    )
    jobs: dict[str, dict[str, Any]] = workflow["jobs"]
    return jobs


def test_ci_job_names(baked_project: Path) -> None:
    """CI runs exactly the jobs the template documents."""
    assert set(load_ci_jobs(baked_project)) == {
        "build",
        "docs",
        "e2e",
        "gate",
        "lint",
        "renovate",
        "test",
        "type-check",
    }


def test_ci_has_gate_needing_every_job(baked_project: Path) -> None:
    """The ``gate`` job aggregates every other job and fails on a non-success."""
    jobs = load_ci_jobs(baked_project)
    gate = jobs["gate"]
    assert set(gate["needs"]) == set(jobs) - {"gate"}
    assert gate["if"] == "always()"
    fail_conditions = [step.get("if", "") for step in gate["steps"]]
    assert any(
        all(result in condition for result in ("failure", "cancelled", "skipped"))
        for condition in fail_conditions
    )


def test_ci_is_one_workflow(baked_project: Path) -> None:
    """``build.yml`` is the only workflow, so ``gate`` can need every job."""
    workflows = baked_project / ".github" / "workflows"
    assert [path.name for path in workflows.iterdir()] == ["build.yml"]


RE_VALIDATOR_PIN = re.compile(r"^\s+RENOVATE_VERSION: (\S+)$", re.MULTILINE)


def tracked_validator_versions(config: Path, workflow: Path, relative: str) -> set[str]:
    """Returns the versions ``config``'s regex managers extract for ``renovate``.

    Args:
        config: The ``renovate.json`` to read.
        workflow: The workflow file to run its regex managers over.
        relative: The workflow's path from the config's repository root,
            which ``managerFilePatterns`` match against.
    """
    managers = json.loads(config.read_text(encoding="utf-8"))["customManagers"]
    text = workflow.read_text(encoding="utf-8")
    versions = set()
    for manager in managers:
        if not any(
            re.search(pattern.strip("/"), relative)
            for pattern in manager["managerFilePatterns"]
        ):
            continue
        for match_string in manager["matchStrings"]:
            # JavaScript names a group (?<name>…), Python (?P<name>…).
            regex = re.compile(re.sub(r"\(\?<(?=\w)", "(?P<", match_string))
            for match in regex.finditer(text):
                groups = match.groupdict()
                if groups.get("depName") == "renovate":
                    versions.add(groups["currentValue"])
    return versions


def pinned_validator_version(workflow: Path) -> str:
    """Returns the one ``RENOVATE_VERSION`` pin in ``workflow``."""
    versions: list[str] = RE_VALIDATOR_PIN.findall(workflow.read_text(encoding="utf-8"))
    (version,) = versions
    return version


GENERATE_YML = TEMPLATE_ROOT / ".github" / "workflows" / "generate-and-validate.yml"

TEMPLATE_BUILD_YML = (
    TEMPLATE_ROOT
    / "{{ cookiecutter.github_project_name }}"
    / ".github"
    / "workflows"
    / "build.yml"
)


def test_root_ci_has_gate_needing_every_job() -> None:
    """This repo's ``gate`` needs every other job, so each one blocks a merge."""
    jobs: dict[str, dict[str, Any]] = yaml.safe_load(
        GENERATE_YML.read_text(encoding="utf-8")
    )["jobs"]
    gate = jobs["gate"]
    assert set(gate["needs"]) == set(jobs) - {"gate"}
    assert gate["if"] == "always()"
    assert not any("matrix" in job.get("strategy", {}) for job in jobs.values())
    fail_step = "".join(step.get("run", "") for step in gate["steps"])
    assert '!= "success"' in fail_step
    assert "exit 1" in fail_step


def test_root_ci_is_one_workflow() -> None:
    """This repo has one workflow, since ``gate``'s needs can't reach another."""
    workflows = TEMPLATE_ROOT / ".github" / "workflows"
    assert [path.name for path in workflows.iterdir()] == ["generate-and-validate.yml"]


@pytest.mark.parametrize(
    "workflow",
    [GENERATE_YML, TEMPLATE_BUILD_YML],
    ids=["generate-and-validate.yml", "template build.yml"],
)
def test_root_renovate_tracks_validator_pin(workflow: Path) -> None:
    """This repo's renovate.json extracts each workflow's validator pin."""
    relative = workflow.relative_to(TEMPLATE_ROOT).as_posix()
    assert tracked_validator_versions(
        TEMPLATE_ROOT / "renovate.json", workflow, relative
    ) == {pinned_validator_version(workflow)}


def test_renovate_tracks_validator_pin(baked_project: Path) -> None:
    """A generated project's renovate.json extracts build.yml's validator pin."""
    relative = ".github/workflows/build.yml"
    workflow = baked_project / relative
    assert tracked_validator_versions(
        baked_project / "renovate.json", workflow, relative
    ) == {pinned_validator_version(workflow)}


def test_validator_pins_agree() -> None:
    """This repo's CI and the template's run the same validator version."""
    assert pinned_validator_version(GENERATE_YML) == pinned_validator_version(
        TEMPLATE_BUILD_YML
    )
