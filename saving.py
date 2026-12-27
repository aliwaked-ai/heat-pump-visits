"""What does an expert visit to a heat pump save, and at which hours?
Data: 15-minute meter readings of homes in the canton of Zurich (HEAPO, https://zenodo.org/records/15056919). Put heapo_data.zip next to this file.
Writes saving.npz: the saving of every visited home in every hour of 2016, the weather year of the power system model, and that of ten homes without a visit."""
import sys, zipfile, numpy as np, pandas as pd
opt = dict(a.split('=') for a in sys.argv[1:])                                    # settings for the checks, for example: python saving.py warm=18 out=warm18.npz
WARM, SEED, SHIFT = float(opt.get('warm', 16)), int(opt.get('seed', 1)), int(opt.get('shift', 0))
zf = zipfile.ZipFile(opt.get('zip', 'heapo_data.zip')); files = {n.split('heapo_data/')[-1]: n for n in zf.namelist()}
read = lambda f, **k: pd.read_csv(zf.open(files[f]), sep=';', **k)

homes = read('meta_data/households.csv').merge(read('meta_data/meta_data.csv'), on='Household_ID', how='left').set_index('Household_ID').dropna(subset='Weather_ID')
if 'solar' not in opt: homes = homes[homes.Installation_HasPVSystem != True]      # own solar power hides part of the use from the meter
visited = homes.index[(homes.Group == 'treatment') & (homes.Protocols_HasMultipleVisits != True)]; others = homes.index[homes.Group == 'control']

def cold(temperature): return (WARM - temperature.rolling(24, min_periods=1).mean()).clip(lower=0)     # heating need: degrees below 16 over the last 24 hours
weather = {w: cold(read(f'weather_data/hourly/{w}.csv', index_col='Timestamp', parse_dates=True).Temperature_avg_hourly) for w in homes.Weather_ID.unique()}
year = pd.read_csv('weather_2016.csv', index_col=0, parse_dates=True).degrees.tz_localize('UTC'); Y = cold(year).values

def meter(home):                                                                  # hourly use of one home, the cold outside, and before or after the visit
    if f'smart_meter_data/15min/{home}.csv' not in files: return pd.DataFrame(dict(use=[], cold=[], side=[]), pd.DatetimeIndex([], tz='UTC'))
    d = read(f'smart_meter_data/15min/{home}.csv', index_col='Timestamp'); d.index = pd.to_datetime(d.index.str[:19], utc=True); d = d[:opt.get('until')]
    use = d.kWh_received_Total.fillna(d.kWh_received_HeatPump + d.kWh_received_Other).resample('h').sum(min_count=4)
    return pd.DataFrame(dict(use=use, cold=weather[homes.Weather_ID[home]].reindex(use.index), side=d.AffectsTimePoint.resample('h').first().astype('category'))).dropna()

def terms(t, x):                                                                  # one row per hour: constant, cold, cold squared, Saturday, Sunday
    day = t.tz_convert('Europe/Zurich').day_of_week; return np.c_[np.ones(len(x)), x, x**2, day == 5, day == 6]
def curve(d, coldest):                                                            # one regression per hour of the day, applied to the weather of 2016
    out = np.empty(len(Y))
    for h in range(24):
        s, y = d[d.index.hour == h], year.index.hour == h
        out[y] = terms(year.index[y], np.minimum(Y[y], coldest)) @ np.linalg.lstsq(terms(s.index, s.cold.values), s.use.values, rcond=None)[0]
    return out
def enough(d): return len(d) >= 90 * 24 and (d.cold > WARM - 10).sum() >= 30 * 24     # at least 90 days, 30 of them below 10 degrees
def saving(d, date):                                                              # use before the date, and use before minus use after, in the same weather
    a, b = d[d.index < date], d[d.index >= date]
    if not (enough(a) and enough(b)): return None
    coldest = min(a.cold.max(), b.cold.max()); x, y = curve(a, coldest), curve(b, coldest)
    return None if abs(1 - y.sum() / x.sum()) > .5 else (x, x - y)                # a change of more than half: new car, solar roof or empty home

rng = np.random.default_rng(SEED); rows, span, Q = [], {}, pd.Timedelta(days=90)  # span: first and last hour of every home read so far, so that no home has to stay in memory
PRETEND = 'pretend' in opt                                                        # check: homes without a visit play the visited homes, with the real dates
if PRETEND: dates, visited = np.load('saving.npz')['date'], rng.permutation(others)[:240]
for k, home in enumerate(visited):
    d = meter(home); after = d.index[d.index >= str(dates[k % len(dates)])] if PRETEND else d.index[d.side == 'after visit']
    if not len(after) or after[0] == d.index[0]: continue
    if SHIFT: d = d[d.index < after[0]]                                           # check: pretend the visit was some days earlier and drop what came after it
    d, date = d[d.side != 'during visit'], after[0] - pd.Timedelta(days=SHIFT); d = d[abs(d.index - date) <= pd.Timedelta(days=int(opt.get('window', 9999)))]
    r = saving(d, date); same = []
    if r is None: continue
    for other in rng.permutation(others):                                         # ten random homes without a visit, same date and same months
        if other in span and (span[other][0] > date - Q or span[other][1] < date + Q): continue      # less than 90 days on one side: skip it without reading it again
        o = meter(other); span[other] = (o.index[0], o.index[-1]) if len(o) else (date, date)
        o = saving(o[(o.index >= d.index[0]) & (o.index <= d.index[-1])], date)
        if o: same.append(o)
        if len(same) == 10: rows.append((home, str(date)[:10], *r, np.mean([o[1] for o in same], 0), [[o[0].sum(), o[1].sum()] for o in same])); break
home, date, before, saved, other, other_year = zip(*rows)
np.savez_compressed(opt.get('out', 'saving.npz'), home=home, date=date, before=np.float32(before), saved=np.float32(saved), other=np.float32(other), other_year=other_year)
print(len(rows), 'visited homes used, each compared with ten homes without a visit')
