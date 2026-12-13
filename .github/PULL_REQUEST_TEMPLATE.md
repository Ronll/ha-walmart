## Summary

<!-- What does this change and why? -->

## Checklist

- [ ] Checked current HA developer docs / blog, HACS docs and tool versions for anything this change touches
- [ ] `uv run pre-commit run --all-files` passes (ruff, mypy strict, basedpyright, …)
- [ ] `uv run pytest` passes (coverage stays at 100%)
- [ ] New email patterns have a test case and no personal data
- [ ] `CHANGELOG.md` updated under "Unreleased"; `manifest.json` and `pyproject.toml` versions bumped together if releasing
- [ ] `quality_scale.yaml` updated if a rule's status changed
- [ ] README / AGENTS.md updated if behaviour or architecture changed
