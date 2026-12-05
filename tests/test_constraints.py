"""The cap the app's slider starts at."""

import pytest

from optimizer.constraints import check_cap, default_max_weight


@pytest.mark.parametrize("n_assets", [1, 2, 3, 10, 30])
def test_default_cap_is_100_percent(n_assets):
    assert default_max_weight(n_assets) == 1.0


@pytest.mark.parametrize("n_assets", range(1, 61))
def test_default_cap_is_feasible_for_every_number_of_assets(n_assets):
    assert default_max_weight(n_assets) == 1.0
    assert check_cap(n_assets, default_max_weight(n_assets)).feasible
