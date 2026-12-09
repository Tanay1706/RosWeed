from aqua_dashboard import core


def test_dashboard_is_read_only_and_versioned():
    assert core.DASHBOARD_SCHEMA_VERSION == 1
    assert core.DASHBOARD_IS_READ_ONLY is True
