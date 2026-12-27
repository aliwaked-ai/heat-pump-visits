"""Puts the main result and all checks into one table, checks.csv. The files in checks/ come from saving.py with other settings, see README.md."""
import os, zipfile, numpy as np, pandas as pd
rows = []
def add(name, e, use=None, f=np.mean):                                                           # mean (or another statistic f) and 95% interval from 2,000 redraws of the homes
    rng = np.random.default_rng(0); n = len(e); low, high = np.percentile([f(e[rng.integers(0, n, n)]) for _ in range(2000)], [2.5, 97.5]); rows.append((name, n, f(e), low, high, 100 * f(e) / use.mean()))
def trimmed(e): k = len(e) // 10; return np.sort(e)[k:-k].mean()                                 # mean without the 10% largest and the 10% smallest values
def load(f): d = np.load(f); own, o = d['saved'].astype(float).sum(1), d['other_year']; return own, o[..., 1].mean(1), d['before'].astype(float).sum(1), d
own, other, use, d = load('saving.npz'); add('Visited homes', own, use); add('Homes without a visit', other, d['other_year'][..., 0].mean(1)); add('The visit alone', own - other, use)
for name, f in {'Other draw of homes (1)': 'seed2', 'Other draw of homes (2)': 'seed3', 'Heating need below 14 °C': 'warm14', 'Heating need below 18 °C': 'warm18', 'With solar homes': 'solar', 'Until August 2022': 'until_august_2022', 'One year each side': 'one_year',
                'Test: date one year early': 'one_year_early', 'Test: no visit at all': 'no_visit'}.items():
    if os.path.exists(f'checks/{f}.npz'): a, b, u, _ = load(f'checks/{f}.npz'); add(name, a - b, u)
if os.path.exists('checks/second_way.npz'): s = np.load('checks/second_way.npz'); add('Second method', s['e'], s['use'])
add('Median of the homes', own - other, use, np.median); add('Without the top and bottom 10%', own - other, use, trimmed)
late = d['date'] >= '2022-09-01'; add('Visits before September 2022', (own - other)[~late], use[~late]); add('Visits from September 2022', (own - other)[late], use[late])
q = pd.read_csv(zipfile.ZipFile('heapo_data.zip').open('heapo_data/reports/protocols.csv'), sep=';').set_index('Household_ID').loc[d['home']].astype(str); yes = lambda c: (q[c] == 'True').values
curve = yes('HeatPump_HeatingCurveSetting_Changed'); changed = curve | yes('HeatPump_HeatingLimitSetting_Changed') | yes('DHW_TemperatureSetting_Changed') | yes('HeatDistribution_Circulation_PumpStagePosition_Changed')
changed |= yes('HeatPump_NightSetbackSetting_Activated_BeforeVisit') & (q.HeatPump_NightSetbackSetting_Activated_AfterVisit == 'False').values
add('Settings changed', (own - other)[changed], use[changed]); add('Heating curve changed', (own - other)[curve], use[curve]); add('No setting changed', (own - other)[~changed], use[~changed])
out = pd.DataFrame(rows, columns=['name', 'homes', 'kWh a year', 'low', 'high', '% of use']); print(out.round(1).to_string()); out.round(2).to_csv('checks.csv', index=False)
