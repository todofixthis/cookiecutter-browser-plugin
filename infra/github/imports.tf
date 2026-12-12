# Adoption only: remove this file once the maintainer confirms the first apply
# has run, or on any PR whose plan fails on one of these addresses. The first
# apply runs from a local develop branched from an up-to-date main, which the
# module's push step then pushes
import {
  id = "cookiecutter-browser-plugin"
  to = module.repository.github_branch_default.this
}

import {
  id = "cookiecutter-browser-plugin"
  to = module.repository.github_repository.this
}

import {
  id = "cookiecutter-browser-plugin"
  to = module.repository.github_repository_dependabot_security_updates.this
}

# The hand-made "default" ruleset, on main and the default branch. Imported as
# trunk-main rather than trunk-develop, so main stays protected through the
# apply; the module creates trunk-develop
import {
  id = "cookiecutter-browser-plugin:23849990"
  to = module.repository.github_repository_ruleset.trunk["main"]
}

import {
  id = "cookiecutter-browser-plugin"
  to = module.repository.github_repository_vulnerability_alerts.this
}
