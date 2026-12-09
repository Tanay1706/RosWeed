from aqua_world_gen import core


def test_map_dimensions_are_computed_from_size_and_resolution():
    assert core.map_cells_from_size((12.0, 18.0), 0.25) == (48, 72)


def test_invalid_resolution_is_rejected():
    try:
        core.map_cells_from_size((30.0, 30.0), 0.0)
    except ValueError:
        pass
    else:
        raise AssertionError("zero resolution must be rejected")
