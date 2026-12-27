"""What did the visit save, and what is that worth to the power system? Use of every hour (saving.npz) times the price of that hour (prices.csv)."""
import sys, numpy as np, pandas as pd
P = pd.read_csv('prices.csv', index_col=0, parse_dates=True); P = P.reindex(pd.date_range('2016-01-01', periods=8784, freq='h'), method='ffill')
d = np.load(sys.argv[1] if len(sys.argv) > 1 else 'saving.npz'); own, other, before = (d[k].astype(float) for k in ('saved', 'other', 'before'))
year = np.c_[np.ones(8784), P.values / 1000]; own, other, use = own @ year, other @ year, before.sum(1)      # per home: kWh a year, then EUR a year in each country
o = d['other_year']; high, high_o = use > np.median(use), o[..., 0] > np.median(use)                         # homes above the median use, visited and not visited
part = lambda i, k: own[i][high[i] == k][:, 0].mean() - o[i][high_o[i] == k][:, 1].mean()

def result(i):                                                                                               # i: the homes, or a redraw of them
    a, b, e = own[i].mean(0), other[i].mean(0), (own - other)[i].mean(0); u = use[i].mean()
    return [a[0], 100 * a[0] / u, a[1], b[0], 100 * b[0] / o[i][..., 0].mean(), b[1], e[0], 100 * e[0] / u, *e[1:], 100 * ((own[:, 0] / use)[i] - (o[..., 1] / o[..., 0]).mean(1)[i]).mean(), part(i, True), part(i, False)]
rng = np.random.default_rng(0); n = len(use); draw = np.array([result(rng.integers(0, n, n)) for _ in range(2000)])   # 95% interval: redraw the homes 2,000 times
names = [f'{who}, {what}' for who in ('visited homes, before minus after', 'homes without a visit, same months') for what in ('kWh a year', '% of use', 'EUR a year in CH')]
names += ['the visit alone, kWh a year', 'the visit alone, % of use'] + [f'the visit alone, EUR a year in {z}' for z in P] + ['the visit alone, mean of the % of each home', 'the visit alone, homes above the median use, kWh', 'the visit alone, homes below the median use, kWh']
out = pd.DataFrame(dict(estimate=result(np.arange(n)), low=np.percentile(draw, 2.5, 0), high=np.percentile(draw, 97.5, 0)), names)
print(n, 'visited homes, mean use', use.mean().round(), 'kWh a year'); print(out.round(1).to_string()); out.round(3).to_csv('results.csv')

heat = pd.read_csv('heatpump_use.csv', index_col=0).use.values; worth = lambda p: dict(zip(P, (heat @ p.values / heat.sum() / p.values.mean(0)).round(2).tolist()))
print('one MWh saved at heat pumps, in MWh of constant demand:', worth(P)); print('the same with monthly mean prices:', worth(P.groupby(P.index.month).transform('mean')))
t = P.index.tz_localize('UTC').tz_convert('Europe/Zurich')                                                   # the entry for a model with 288 typical hours: four seasons, three kinds of day, 24 hours
key = [np.array(['winter', 'spring', 'summer', 'autumn'])[t.month % 12 // 3], np.where(t.day_of_week == 5, 'Saturday', np.where(t.day_of_week == 6, 'Sunday', 'working day')), t.hour]
e = d['saved'].astype(float) - d['other']; days = pd.DataFrame(e.T).groupby(key).sum(); low, up = np.percentile([days.values[:, rng.integers(0, n, n)].mean(1) for _ in range(2000)], [2.5, 97.5], 0)
entry = pd.DataFrame(dict(kWh_saved_per_home=days.mean(axis=1), low=low, high=up, share_of_heat_pump_use=pd.Series(heat / heat.sum()).groupby(key).sum())).join(P.reset_index(drop=True).groupby(key).mean().add_prefix('price_'))
entry.rename_axis(['season', 'day', 'hour']).round(5).to_csv('module_entry.csv')
