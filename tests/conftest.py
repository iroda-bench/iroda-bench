import pytest


def pytest_collection_modifyitems(config, items):
    """Run the harness builds only when `-m` selects them.

    They download each agent CLI from the npm registry and two of them need
    `--extra providers`, so a plain `pytest` run leaves them out.
    """
    if "harness" in (config.getoption("markexpr") or ""):
        return
    skip = pytest.mark.skip(reason="select with `-m harness`")
    for item in items:
        if "harness" in item.keywords:
            item.add_marker(skip)
