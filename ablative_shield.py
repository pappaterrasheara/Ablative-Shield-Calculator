"""Ablative heat shield estimates for atmospheric reentry.

Three steps, each usable on its own:

  1. Heat flux at the nose, from speed, altitude and nose radius
     (Sutton-Graves: q = k * sqrt(rho / r_nose) * V^3)
  2. How fast the shield burns away at that heat flux
     (recession rate = q / (density * effective heat of ablation))
  3. How much burns away over the whole heat pulse, in depth and mass

Run it:
    python ablative_shield.py                     example capsule back from orbit
    python ablative_shield.py heat-flux --velocity 7500 --altitude 65000 --nose-radius 1
    python ablative_shield.py shield --heat-flux 900000 --duration 300 --density 270 --heat-of-ablation 30e6 --area 4
    python ablative_shield.py lifetime --mass 50 --rate 0.2
    python ablative_shield.py plot
"""

import argparse
import math

G0 = 9.80665
R_AIR = 287.05

# Sutton-Graves constant for Earth's atmosphere, kg^0.5 / m
# (Sutton and Graves, 1971). Convective heating only.
K_EARTH = 1.7415e-4

# Example ablator. Illustrative numbers: real effective heats of ablation
# depend strongly on the heat flux and are measured in arc-jet tests.
EXAMPLE_DENSITY = 270.0          # kg/m^3, a low-density ablator
EXAMPLE_HEAT_OF_ABLATION = 30e6  # J/kg

# 1976 US Standard Atmosphere up to 86 km:
# (base altitude m, base temperature K, lapse rate K/m)
_LAYERS = [
    (0.0,     288.15, -0.0065),
    (11000.0, 216.65,  0.0),
    (20000.0, 216.65,  0.0010),
    (32000.0, 228.65,  0.0028),
    (47000.0, 270.65,  0.0),
    (51000.0, 270.65, -0.0028),
    (71000.0, 214.65, -0.0020),
]
MAX_ALTITUDE = 86000.0


def _layer_pressure(h, base_h, base_T, lapse, base_P):
    if lapse == 0.0:
        return base_P * math.exp(-G0 * (h - base_h) / (R_AIR * base_T))
    T = base_T + lapse * (h - base_h)
    return base_P * (T / base_T) ** (-G0 / (R_AIR * lapse))


_BASE_P = [101325.0]
for (h0, T0, L0), (h1, _, _) in zip(_LAYERS, _LAYERS[1:]):
    _BASE_P.append(_layer_pressure(h1, h0, T0, L0, _BASE_P[-1]))


def air_density(altitude_m):
    """Air density (kg/m^3) from the 1976 standard atmosphere, 0 to 86 km."""
    if not 0 <= altitude_m <= MAX_ALTITUDE:
        raise ValueError(f"Altitude has to be between 0 and {MAX_ALTITUDE / 1000:g} km.")
    i = max(k for k, layer in enumerate(_LAYERS) if altitude_m >= layer[0])
    base_h, base_T, lapse = _LAYERS[i]
    T = base_T + lapse * (altitude_m - base_h)
    P = _layer_pressure(altitude_m, base_h, base_T, lapse, _BASE_P[i])
    return P / (R_AIR * T)


def stagnation_heat_flux(velocity, altitude, nose_radius):
    """Convective heat flux at the nose (W/m^2), Sutton-Graves.

    A bigger, blunter nose spreads the heat out, which is why capsules are blunt.
    It leaves out radiative heating from the hot gas, which starts to matter
    above roughly 10 km/s (coming back from the Moon or Mars).
    """
    if velocity <= 0 or nose_radius <= 0:
        raise ValueError("Velocity and nose radius have to be greater than zero.")
    return K_EARTH * math.sqrt(air_density(altitude) / nose_radius) * velocity ** 3


def recession_rate(heat_flux, density, heat_of_ablation):
    """How fast the surface burns away (m/s) at a given heat flux."""
    if heat_flux < 0 or density <= 0 or heat_of_ablation <= 0:
        raise ValueError("Heat flux can't be negative; density and heat of ablation have to be greater than zero.")
    return heat_flux / (density * heat_of_ablation)


def heat_load(peak_heat_flux, duration, shape="triangle"):
    """Total heat per square meter over the pulse (J/m^2).

    "triangle": heating rises to the peak and falls back, the usual reentry shape
    "constant": the peak lasts the whole time, which is the conservative case
    """
    if peak_heat_flux < 0 or duration < 0:
        raise ValueError("Heat flux and duration can't be negative.")
    factor = {"triangle": 0.5, "constant": 1.0}.get(shape)
    if factor is None:
        raise ValueError('Shape has to be "triangle" or "constant".')
    return factor * peak_heat_flux * duration


def ablation(heat_load_j_m2, density, heat_of_ablation, area=None):
    """Depth (m) and mass (kg/m^2, and kg over the area if given) burned away."""
    if density <= 0 or heat_of_ablation <= 0:
        raise ValueError("Density and heat of ablation have to be greater than zero.")
    mass_per_area = heat_load_j_m2 / heat_of_ablation
    result = {"depth": mass_per_area / density, "mass_per_area": mass_per_area}
    if area is not None:
        if area <= 0:
            raise ValueError("Area has to be greater than zero.")
        result["mass"] = mass_per_area * area
    return result


def calculate_burn_time(mass_total, ablation_rate):
    """How long (s) a shield of mass_total (kg) lasts at a constant ablation_rate (kg/s)."""
    if ablation_rate <= 0:
        raise ValueError("Ablation rate has to be greater than zero.")
    if mass_total < 0:
        raise ValueError("Mass can't be negative.")
    return mass_total / ablation_rate


# ---------------------------------------------------------------- output

def print_heat_flux(velocity, altitude, nose_radius):
    q = stagnation_heat_flux(velocity, altitude, nose_radius)
    print(f"Nose heat flux at {velocity:,.0f} m/s, {altitude / 1000:g} km, {nose_radius:g} m nose radius")
    print(f"  Air density   {air_density(altitude):.3e} kg/m^3")
    print(f"  Heat flux     {q / 1e6:.3f} MW/m^2  ({q / 1e4:.0f} W/cm^2)")
    return q


def print_shield(q, duration, density, h_abl, area, shape):
    Q = heat_load(q, duration, shape)
    a = ablation(Q, density, h_abl, area)
    print(f"Shield: {density:g} kg/m^3, effective heat of ablation {h_abl / 1e6:g} MJ/kg")
    print(f"  {'Recession at peak':<22}{recession_rate(q, density, h_abl) * 1000:8.3f} mm/s")
    print(f"  {'Heat load':<22}{Q / 1e6:8.1f} MJ/m^2 over {duration:g} s ({shape} pulse)")
    print(f"  {'Burned away':<22}{a['depth'] * 1000:8.1f} mm deep, {a['mass_per_area']:.2f} kg per m^2")
    if area is not None:
        print(f"  {f'Over {area:g} m^2':<22}{a['mass']:8.1f} kg of ablator")
    print("  Plus insulation underneath, which this doesn't size (see the README).")


def plot_heat_flux(save_path=None, altitude=65000.0):
    """Nose heat flux vs nose radius at one altitude, for two entry speeds."""
    import matplotlib.pyplot as plt

    radii = [0.1 + 0.02 * i for i in range(246)]      # 0.1 to 5 m
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for v, label in [(7500, "7.5 km/s, back from low Earth orbit"), (11000, "11 km/s, back from the Moon")]:
        q = [stagnation_heat_flux(v, altitude, r) / 1e6 for r in radii]
        ax.plot(radii, q, linewidth=2, label=label)
    ax.set_xlabel("Nose radius (m)")
    ax.set_ylabel("Nose heat flux (MW/m^2)")
    ax.set_title(f"Why capsules are blunt: heating at {altitude / 1000:g} km drops with a bigger nose")
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150)
    else:
        plt.show()
    plt.close(fig)


def main(argv=None):
    p = argparse.ArgumentParser(description="Ablative heat shield estimates for reentry.")
    sub = p.add_subparsers(dest="cmd")

    h = sub.add_parser("heat-flux", help="heat flux at the nose")
    h.add_argument("--velocity", type=float, required=True, help="speed, m/s")
    h.add_argument("--altitude", type=float, required=True, help="altitude, m (0 to 86,000)")
    h.add_argument("--nose-radius", type=float, required=True, help="nose radius, m")

    s = sub.add_parser("shield", help="how much of the shield burns away")
    s.add_argument("--heat-flux", type=float, required=True, help="peak heat flux, W/m^2")
    s.add_argument("--duration", type=float, required=True, help="length of the heat pulse, s")
    s.add_argument("--shape", choices=["triangle", "constant"], default="triangle")
    s.add_argument("--density", type=float, default=EXAMPLE_DENSITY, help="ablator density, kg/m^3")
    s.add_argument("--heat-of-ablation", type=float, default=EXAMPLE_HEAT_OF_ABLATION, help="effective heat of ablation, J/kg")
    s.add_argument("--area", type=float, help="shield area, m^2 (optional)")

    t = sub.add_parser("lifetime", help="how long a shield lasts at a constant ablation rate")
    t.add_argument("--mass", type=float, required=True, help="ablator mass, kg")
    t.add_argument("--rate", type=float, required=True, help="ablation rate, kg/s")

    sub.add_parser("plot", help="heat flux vs nose radius")

    args = p.parse_args(argv)
    try:
        if args.cmd == "heat-flux":
            print_heat_flux(args.velocity, args.altitude, args.nose_radius)
        elif args.cmd == "shield":
            print_shield(args.heat_flux, args.duration, args.density, args.heat_of_ablation, args.area, args.shape)
        elif args.cmd == "lifetime":
            print(f"The shield lasts {calculate_burn_time(args.mass, args.rate):.1f} s at {args.rate:g} kg/s.")
        elif args.cmd == "plot":
            plot_heat_flux()
        else:   # no command: the example capsule
            q = print_heat_flux(7500, 65000, 1.0)
            print()
            print_shield(q, 300, EXAMPLE_DENSITY, EXAMPLE_HEAT_OF_ABLATION, 4.0, "triangle")
            print("\nMore: python ablative_shield.py --help")
    except ValueError as err:
        p.error(str(err))


if __name__ == "__main__":
    main()
