"""The same question asked another way: daily totals, one straight-line regression per home, and every comparison home of the same months instead of ten."""
import zipfile, numpy as np, pandas as pd
zf = zipfile.ZipFile('heapo_data.zip'); read = lambda f, **k: pd.read_csv(zf.open('heapo_data/' + f), sep=';', **k)
homes = read('meta_data/households.csv').set_index('Household_ID'); homes = homes[homes.Installation_HasPVSystem.astype(str) != 'True']
degrees = lambda t: (16 - t.resample('D').mean()).clip(lower=0)                                  # heating need of a day
weather = {w: degrees(read(f'weather_data/hourly/{w}.csv', index_col='Timestamp', parse_dates=True).Temperature_avg_hourly) for w in homes.Weather_ID.unique()}
need = degrees(pd.read_csv('weather_2016.csv', index_col=0, parse_dates=True).degrees).sum()     # heating need of 2016

def daily(home):
    d = read(f'smart_meter_data/15min/{home}.csv', index_col='Timestamp', parse_dates=True); use = d.kWh_received_Total.fillna(d.kWh_received_HeatPump + d.kWh_received_Other)
    use = use.resample('D').sum(min_count=96); return pd.DataFrame(dict(use=use, need=weather[homes.Weather_ID[home]].reindex(use.index))).dropna()
def change(d, date):                                                                             # use = a + b * need, with another a and b after the date
    after = (d.index >= date).astype(float)
    if min(after.sum(), (1 - after).sum()) < 90 or min(((d.need > 6) & (after == k)).sum() for k in (0, 1)) < 30: return None
    a, b, c, e = np.linalg.lstsq(np.c_[np.ones(len(d)), d.need, after, after * d.need], d.use.values, rcond=None)[0]
    before, saved = 366 * a + b * need, -(366 * c + e * need); return (before, saved) if before > 0 and abs(saved) < .5 * before else None

main = np.load('saving.npz'); others = [daily(h) for h in homes.index[homes.Group == 'control'] if f'heapo_data/smart_meter_data/15min/{h}.csv' in zf.namelist()]; rows = []
for home, date in zip(main['home'], main['date']):
    date = pd.Timestamp(str(date), tz='UTC'); d = daily(home); d = d[d.index != date - pd.Timedelta(days=1)]          # the day of the visit is left out
    r, o = change(d, date), [x for x in (change(q[d.index[0]:d.index[-1]], date) for q in others) if x]
    if r and len(o) >= 10: rows.append((*r, np.mean([x[1] for x in o])))
before, saved, other = np.array(rows).T; e = saved - other; np.savez('checks/second_way.npz', e=e, use=before); rng = np.random.default_rng(0); low, high = np.percentile([rng.choice(e, len(e)).mean() for _ in range(2000)], [2.5, 97.5])
print(len(e), f'visited homes: {saved.mean():.0f} kWh a year less after the visit, homes without a visit {other.mean():.0f}, the visit alone {e.mean():.0f} ({low:.0f} to {high:.0f}), {100 * e.mean() / before.mean():.1f}% of use')
