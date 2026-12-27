"""Do the prices hold for a larger change? Solves the power system again with less heat pump use or with data centres in Switzerland, about five minutes."""
import pandas as pd, system as s
base = s.solve(); price = base.buses_t.marginal_price.CH; flat = s.load.CH * 0 + 1
for name, twh, shape in (('heat pump use', -2, s.heatpump.CH), ('data centres', 3.4, flat), ('data centres', 7.3, flat)):
    add = twh * 1e6 * shape / shape.sum(); again = s.solve(add=pd.DataFrame({z: add * (z == 'CH') for z in s.Z}))     # MW in every hour, only in Switzerland
    print(f'{name} {twh:+} TWh: the cost of the whole system changes by {(again.objective - base.objective) / 1e6:+.1f} million EUR, the prices say {(add.resample("3h").sum() * price).sum() / 1e6:+.1f}', flush=True)
