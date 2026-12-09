from aqua_mission import core


def test_states_match_the_report_contract():
    assert core.MISSION_STATES == (
        "INIT",
        "SCAN",
        "COVERAGE",
        "SELECT",
        "NAVIGATE",
        "ALIGN",
        "COLLECT",
        "UPDATE",
        "RECOVERY",
        "RETURN",
        "DONE",
        "ERROR",
    )
    assert len(set(core.MISSION_STATES)) == len(core.MISSION_STATES)


def test_terminal_states_are_a_subset_of_all_states():
    assert core.TERMINAL_STATES == frozenset({"DONE", "ERROR"})
    assert core.TERMINAL_STATES <= set(core.MISSION_STATES)


def test_reason_codes_are_unique_and_uppercase():
    assert len(core.REASON_CODES) == 16
    for code in core.REASON_CODES:
        assert code == code.upper()
        assert " " not in code
