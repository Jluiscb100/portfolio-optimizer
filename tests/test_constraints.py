"""The cap the app's slider starts at."""

import pytest

from optimizer.constraints import DEFAULT_CAP, DEFAULT_CAP_MARGIN, check_cap, default_max_weight


@pytest.mark.parametrize(("n_assets", "cap"), [(10, 0.30), (3, 0.38), (2, 0.55), (1, 1.0)])
def test_default_cap_examples(n_assets, cap):
    assert default_max_weight(n_assets) == cap


@pytest.mark.parametrize("n_assets", range(1, 61))
def test_default_cap_for_every_number_of_assets(n_assets):
    cap = default_max_weight(n_assets)
    assert check_cap(n_assets, cap).feasible and cap >= 1 / n_assets
    assert DEFAULT_CAP <= cap <= 1.0
    assert cap == int(round(cap * 100)) / 100  # a whole percent, as the slider's steps
    rule = min(1.0, max(DEFAULT_CAP, 1 / n_assets + DEFAULT_CAP_MARGIN))
    assert abs(cap - rule) <= 0.005 + 1e-12  # the rule, to the nearest percent
    if n_assets >= 4:
        assert cap == DEFAULT_CAP


def test_default_cap_constants():
    assert DEFAULT_CAP == 0.30 and DEFAULT_CAP_MARGIN == 0.05
