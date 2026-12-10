# Ablative Shield Calculator

A Python tool for rough heat shield estimates during reentry: how hot the nose gets, how fast an ablative shield burns away, and how much of it is gone by the end of the heat pulse.

An ablative shield protects the spacecraft by sacrificing itself: the surface chars, melts and vaporizes, and that carries the heat away instead of letting it soak into the structure.

![Nose heat flux vs nose radius, back from orbit and back from the Moon](docs/heat_flux_vs_nose_radius.png)

## Running it

```bash
python ablative_shield.py
```

```
Nose heat flux at 7,500 m/s, 65 km, 1 m nose radius
  Air density   1.493e-04 kg/m^3
  Heat flux     0.898 MW/m^2  (90 W/cm^2)

Shield: 270 kg/m^3, effective heat of ablation 30 MJ/kg
  Recession at peak        0.111 mm/s
  Heat load                134.7 MJ/m^2 over 300 s (triangle pulse)
  Burned away               16.6 mm deep, 4.49 kg per m^2
  Over 4 m^2                18.0 kg of ablator
  Plus insulation underneath, which this doesn't size (see the README).
```

That's a capsule coming back from low Earth orbit, around peak heating, with a 4 m² heat shield.

## The three steps

Each one is its own command, so you can start wherever your numbers are.

**1. Heat flux at the nose** (Sutton-Graves):

```bash
python ablative_shield.py heat-flux --velocity 7500 --altitude 65000 --nose-radius 1
```

```
q = k * sqrt(rho / r_nose) * V^3        k = 1.7415e-4 for Earth
```

Heating goes up with the **cube** of speed, so coming back from the Moon at 11 km/s heats the nose about 3 times more than coming back from orbit. And a bigger, blunter nose spreads the heat out, which is why capsules aren't pointy (the plot above). Air density comes from the 1976 standard atmosphere, up to 86 km.

**2 and 3. How much of the shield burns away:**

```bash
python ablative_shield.py shield --heat-flux 900000 --duration 300 --area 4
```

```
recession rate = q / (density * effective heat of ablation)
heat load      = 1/2 * peak heat flux * duration     (triangle pulse; use --shape constant for the worst case)
burned depth   = heat load / (density * effective heat of ablation)
```

The **effective heat of ablation** is how many joules it takes to get rid of one kilogram of shield. Use `--density` and `--heat-of-ablation` for your own material.

**How long a shield lasts at a constant ablation rate** (kg of ablator, kg/s):

```bash
python ablative_shield.py lifetime --mass 50 --rate 0.2
```

And `plot` draws the chart at the top (needs matplotlib, `pip install -r requirements.txt`).

## Good to know

- **The example material is illustrative.** Real effective heats of ablation change a lot with heat flux and are measured in arc-jet tests, so use measured numbers for anything real.
- **It only sizes what burns away.** A real shield also needs enough insulating material underneath so the structure stays cool while heat soaks in after the pulse, and a design margin on top of that.
- **Convective heating only.** Above about 10 km/s the hot gas in front of the capsule also radiates heat, so the Moon-return numbers are on the low side.
- It's for the nose (stagnation point), the hottest spot. The rest of the shield sees less.

## Using it from your own code

```python
from ablative_shield import stagnation_heat_flux, heat_load, ablation

q = stagnation_heat_flux(velocity=7500, altitude=65_000, nose_radius=1.0)
print(ablation(heat_load(q, 300), density=270, heat_of_ablation=30e6, area=4.0))
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

They check the atmosphere against published densities up to 71 km, that heating scales with the cube of speed and drops with a bigger nose, the recession and heat load math against hand-worked numbers, and that bad inputs get rejected. They run on GitHub on every push.

## License

MIT, see [LICENSE](LICENSE).
