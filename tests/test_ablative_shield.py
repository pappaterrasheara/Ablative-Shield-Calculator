"""Tests for the ablative shield calculator. Run with:  python -m pytest"""

import pytest

from ablative_shield import (ablation, air_density, calculate_burn_time, heat_load, main,
                             recession_rate, stagnation_heat_flux)


@pytest.mark.parametrize("h, rho_expected", [
    (0, 1.2250),
    (11_000, 0.36392),
    (51_000, 8.6160e-4),
    (71_000, 6.4211e-5),
])
def test_standard_atmosphere_density(h, rho_expected):
    # published 1976 standard atmosphere densities
    assert air_density(h) == pytest.approx(rho_expected, rel=0.005)


def test_heat_flux_scales_with_velocity_cubed():
    slow = stagnation_heat_flux(5000, 65_000, 1.0)
    fast = stagnation_heat_flux(10_000, 65_000, 1.0)
    assert fast / slow == pytest.approx(8.0)


def test_blunter_nose_heats_less():
    # four times the nose radius, half the heat flux
    sharp = stagnation_heat_flux(7500, 65_000, 0.25)
    blunt = stagnation_heat_flux(7500, 65_000, 1.0)
    assert sharp / blunt == pytest.approx(2.0)


def test_example_heat_flux():
    assert stagnation_heat_flux(7500, 65_000, 1.0) == pytest.approx(0.898e6, rel=0.01)


def test_recession_rate():
    # 1 MW/m^2 into 250 kg/m^3 at 40 MJ/kg: 1e6 / (250 * 4e7) = 0.1 mm/s
    assert recession_rate(1e6, 250, 40e6) == pytest.approx(1e-4)


def test_heat_load_shapes():
    assert heat_load(1e6, 100, "constant") == pytest.approx(1e8)
    assert heat_load(1e6, 100, "triangle") == pytest.approx(5e7)


def test_ablation_depth_and_mass():
    a = ablation(heat_load_j_m2=3e7, density=300, heat_of_ablation=3e7, area=2.0)
    assert a["mass_per_area"] == pytest.approx(1.0)
    assert a["depth"] == pytest.approx(1 / 300)
    assert a["mass"] == pytest.approx(2.0)


def test_original_burn_time():
    assert calculate_burn_time(50, 0.2) == pytest.approx(250)


def test_bad_inputs_are_rejected():
    with pytest.raises(ValueError):
        calculate_burn_time(50, 0)
    with pytest.raises(ValueError):
        air_density(100_000)
    with pytest.raises(ValueError):
        heat_load(1e6, 100, "square")


def test_command_line_runs(capsys):
    main([])
    out = capsys.readouterr().out
    assert "Heat flux" in out and "Burned away" in out
