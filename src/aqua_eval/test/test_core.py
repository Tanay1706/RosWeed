from aqua_eval import core


def test_summary_header_matches_the_artifact_contract():
    assert len(core.SUMMARY_COLUMNS) == 25
    assert core.SUMMARY_COLUMNS[0] == "run_id"
    assert core.SUMMARY_COLUMNS[-3:] == (
        "completed",
        "terminal_phase",
        "failure_reason",
    )


def test_summary_columns_are_unique():
    assert len(set(core.SUMMARY_COLUMNS)) == len(core.SUMMARY_COLUMNS)
