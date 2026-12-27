"""Draws figure.png and writes uses.csv: what the visits saved, and what a megawatt-hour is worth by kind of use in 15 versions of the power system."""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = pd.date_range('2016-01-01', periods=8784, freq='h'); t = H.tz_localize('UTC').tz_convert('Europe/Zurich'); h = t.hour.values
cases = {f[6:-4]: pd.read_csv(f, index_col=0, parse_dates=True).reindex(H, method='ffill') for f in glob.glob('cases/*.csv')}
heat = pd.read_csv('heatpump_use.csv', index_col=0).use.values; degrees = pd.read_csv('weather_2016.csv', index_col=0).degrees.values; office = (t.day_of_week < 5) & (h >= 8) & (h < 18)
USES = {'Cooling above 22 °C': (degrees - 22).clip(0), 'Offices, 8 to 18 h': office, 'Data centre, constant': np.ones(8784), 'Online video, 19 to 23 h': (h >= 19) & (h < 23),
        'Home heating, office hours': heat * office, 'Heat pumps': heat}
rows = [(n, c, z, u @ P[z].values / u.sum() / P[z].mean()) for n, u in USES.items() for c, P in cases.items() for z in P]            # price of the hours of use, relative to the mean price
w = pd.DataFrame(rows, columns=['use', 'case', 'country', 'worth']); w.round(3).to_csv('uses.csv', index=False); w = w[w.country == 'CH']
base = w[w.case == 'base'].set_index('use').worth; low, high = [w.groupby('use').worth.agg(k)[base.index] for k in ('min', 'max')]; print(pd.DataFrame(dict(base=base, low=low, high=high)).round(2).to_string())

r = pd.read_csv('checks.csv').set_index('name'); main = ['Visited homes', 'Homes without a visit', 'The visit alone']
more = ['Second method', 'With solar homes', 'Until August 2022', 'One year each side', 'Settings changed', 'Test: date one year early', 'Test: no visit at all']
fig, (a, b) = plt.subplots(1, 2, figsize=(6.9, 2.9), layout='constrained', width_ratios=[1.2, 1]); y = -np.r_[0:3, 3.6:10.6]; q = r.loc[main + more]; blue, grey = '#1f6f8b', '.45'
color = ['k', 'k', blue] + [grey] * len(more); a.hlines(y, q.low, q.high, color=color, lw=1.6); a.scatter(q['kWh a year'], y, c=color, s=24, zorder=3); a.axvline(0, color='.6', lw=.7, zorder=0)
words = {'The visit alone': 'Effect of the visit', 'Test: date one year early': 'Placebo: one year early', 'Test: no visit at all': 'Placebo: no visit'}      # as in the paper
a.set(yticks=y, yticklabels=[f'{words.get(n, n)} ({int(k)})' for n, k in zip(q.index, q.homes)], xlabel='Electricity saved, kWh per home and year', ylim=(-10.2, .6)); a.get_yticklabels()[2].set_fontweight('bold')
y = np.arange(len(base)); b.hlines(y, low, high, color='.7', lw=4); b.plot(base, y, 'o', color=blue, ms=5); b.axvline(1, color='.6', lw=.7, zorder=0); b.set(yticks=y, yticklabels=base.index, xlabel='Value of one MWh, constant = 1', xlim=(0, 2), ylim=(-.6, 5.6))
for x, s in ((a, 'a'), (b, 'b')): x.set_title(s, loc='left', fontweight='bold', fontsize=10); x.spines[['top', 'right', 'left']].set_visible(False); x.tick_params(labelsize=7, left=False); x.xaxis.label.set_size(8)
fig.savefig('figure.png', dpi=300)
