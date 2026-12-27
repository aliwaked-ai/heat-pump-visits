"""Least-cost power system of Switzerland and its four neighbours around 2040, three-hour steps, weather of 2016.
Writes prices.csv: what one more MWh of electricity costs the whole system, per country and step."""
import os, sys, logging, warnings, pandas as pd, numpy as np, pypsa
warnings.filterwarnings('ignore'); [logging.getLogger(k).setLevel(logging.ERROR) for k in ('pypsa', 'linopy')]
RAW  = 'https://raw.githubusercontent.com/'
DATA = RAW + 'energy-modelling-toolkit/Dispa-SET/b30cc1a4a16b51ef2a1b33b1647647766180864f/Database/'          # European Commission: hourly demand, wind, sun, water, 2016
COST = RAW + 'PyPSA/technology-data/b888a8cc67445e8c183d0e97531790da573c6e71/outputs/costs_2040.csv'          # investment and running costs expected for 2040
Z = ['CH', 'AT', 'DE', 'FR', 'IT']
H = pd.date_range('2016-01-01', periods=8784, freq='h'); LOCAL = H.tz_localize('UTC').tz_convert('Europe/Zurich').hour

def get(url, **k):                                                     # read a file from the web once, afterwards from the folder "data"
    f = 'data/' + url.split('/', 6)[-1].replace('/', '_')
    if not os.path.exists(f): os.makedirs('data', exist_ok=True); pd.read_csv(url, header=None).to_csv(f, index=False, header=False)
    return pd.read_csv(f, **k)
hourly = lambda path: get(DATA + path, index_col=0).set_index(H)
c = get(COST).set_index(['technology', 'parameter']).value
load  = pd.DataFrame({z: get(DATA + f'TotalLoadValue/{z}/1h/2016.csv', header=None)[1].values for z in Z}, index=H)
wsw   = {z: hourly(f'AvailabilityFactors/{z}/1h/2016.csv') for z in Z}                                       # wind, sun and river: share of capacity available
dam   = {z: hourly(f'HydroData/ScaledInflows/{z}/1h/2016_profile_from_2012.csv').HDAM for z in Z}            # water flowing into reservoirs
plant = {z: get(DATA + f'PowerPlants/{z}/clustered.csv').groupby('Technology')[['PowerCapacity', 'STOCapacity', 'STOMaxChargingPower']].sum() for z in Z}
grid  = get(DATA + 'DayAheadNTC/1h/2016.csv', index_col=0).mean()                                            # MW that can flow between two countries
temp  = hourly('Temperatures/temps_2016.csv')[Z] + pd.Series(dict(CH=4, AT=3, DE=0, FR=0, IT=0))             # the data average over the Alps, people live lower

def shape(s): return s / s.mean()                                      # hourly profile with mean 1
lift = (45 - temp).clip(lower=15)                                      # heat pumps: heat need below 16 degrees, water at 45 degrees, efficiency after Ruhnau et al. (2019), eq. 4
heatpump = shape((16 - temp.rolling(24, min_periods=1).mean()).clip(lower=0) / (6.08 - .09 * lift + .0005 * lift**2))
car = shape(pd.Series(np.where((LOCAL >= 17) & (LOCAL < 23), 1, .1), H))  # cars charge mostly in the evening

def build(step=3, co2=150, electric=.15, rate=.05, grid_x=1, wind_x=1, sun_x=1, nuclear=dict(FR=50e3), pv_ch=40e3, wind_ch=4e3, h2=0, add=0):
    year = lambda t, x=1: x * c[t, 'investment'] * 1e3 * (rate / (1 - (1 + rate)**-c[t, 'lifetime']) + c.get((t, 'FOM'), 0) / 100)   # EUR per MW and year
    fuel = lambda t: c[t, 'VOM'] + (c['gas', 'fuel'] + c['gas', 'CO2 intensity'] * co2) / c[t, 'efficiency']                         # EUR per MWh
    r = lambda s: s.resample(f'{step}h').mean()
    demand = r(load * 1.0 + electric * load.mean() * (heatpump.add(car, axis=0)) + add)   # demand of 2016 plus heat pumps and cars
    n = pypsa.Network(); n.set_snapshots(demand.index); n.snapshot_weightings.loc[:, :] = float(step)
    top = dict(pv=dict(CH=pv_ch, AT=40e3, DE=400e3, FR=250e3, IT=200e3), on=dict(CH=wind_ch, AT=20e3, DE=160e3, FR=80e3, IT=50e3), off=dict(DE=70e3, FR=45e3, IT=20e3))  # MW that fit (assumed)
    for z in Z:
        n.add('Bus', z); n.add('Load', z, bus=z, p_set=demand[z])
        build_it = lambda name, t, x=1, **k: n.add('Generator', f'{z} {name}', bus=z, p_nom_extendable=True, capital_cost=year(t, x), **k)
        build_it('sun', 'solar-utility', sun_x, p_nom_max=top['pv'][z], p_max_pu=r(wsw[z].PHOT))
        build_it('wind', 'onwind', wind_x, p_nom_max=top['on'][z], p_max_pu=r(wsw[z].WTON), marginal_cost=c['onwind', 'VOM'])
        if z in top['off']: build_it('sea wind', 'offwind', wind_x, p_nom_max=top['off'][z], p_max_pu=r(wsw[z].WTOF))
        for t in ('CCGT', 'OCGT'): build_it('gas ' + t, t, marginal_cost=fuel(t))
        if z in nuclear: n.add('Generator', z + ' nuclear', bus=z, p_nom=nuclear[z], p_max_pu=.85, marginal_cost=c['nuclear', 'VOM'] + c['nuclear', 'fuel'] / c['nuclear', 'efficiency'])
        river = 4320 if z == 'CH' else plant[z].PowerCapacity.get('HROR', 0)     # the data book all Swiss hydro as reservoirs: 4.3 GW of it are river plants
        n.add('Generator', z + ' river', bus=z, p_nom=river, p_max_pu=r(wsw[z].HROR))
        mw, mwh, pump = plant[z].loc['HPHS']; water = dam[z] * mw
        if z == 'CH': water *= 1 - river * wsw[z].HROR.sum() / water.sum()
        n.add('StorageUnit', z + ' reservoir', bus=z, p_nom=mw, max_hours=mwh / mw, p_min_pu=-pump / mw, efficiency_store=.8, inflow=r(water), cyclic_state_of_charge=True)
        n.add('StorageUnit', z + ' battery', bus=z, p_nom_extendable=True, max_hours=6, efficiency_store=.96, efficiency_dispatch=.96, cyclic_state_of_charge=True,
              capital_cost=year('battery inverter') + 6 * year('battery storage'))
        if h2: n.add('Generator', z + ' hydrogen', bus=z, sign=-1, p_nom_extendable=True, capital_cost=year('electrolysis'), marginal_cost=-h2 * c['electrolysis', 'efficiency'])   # plants that buy power and sell hydrogen
        for y in Z:
            mw = grid.get(f'{z} -> {y}', 0)
            if y != z and mw > 0: n.add('Link', f'{z} to {y}', bus0=z, bus1=y, p_nom=mw * grid_x, efficiency=.98, marginal_cost=.1)
    return n

def solve(solver='hipo', **k):                                         # direct: no problem file to write and read back; augmented: the way to solve each step that needs less memory
    n = build(**k); ok = n.optimize(solver_name='highs', io_api='direct', solver_options=dict(solver=solver, hipo_system='augmented', run_crossover='off', output_flag=False)); assert ok[1] == 'optimal', ok
    return n

CASES = dict(base={}, co2_80=dict(co2=80), co2_250=dict(co2=250), electric_0=dict(electric=0), electric_30=dict(electric=.30), grid_x2=dict(grid_x=2), wind_cheap=dict(wind_x=.7), sun_cheap=dict(sun_x=.7),
             sun_dear=dict(sun_x=1.4), swiss_nuclear=dict(nuclear=dict(FR=50e3, CH=2.2e3)), french_nuclear_half=dict(nuclear=dict(FR=25e3)), rate_8=dict(rate=.08), swiss_pv_25=dict(pv_ch=25e3),
             swiss_wind_10=dict(wind_ch=10e3), hydrogen=dict(h2=100))
if __name__ == '__main__':                                             # python system.py: the main case, about two minutes. python system.py all: 15 cases, about half an hour
    temp.CH.to_frame('degrees').to_csv('weather_2016.csv'); heatpump.CH.to_frame('use').to_csv('heatpump_use.csv'); os.makedirs('cases', exist_ok=True)
    for name in CASES if 'all' in sys.argv else ['base']:
        price = solve(**CASES[name]).buses_t.marginal_price[Z].round(3); price.to_csv(f'cases/{name}.csv'); print(name, 'mean price, EUR/MWh', price.mean().round(1).to_dict())
        if name == 'base': price.to_csv('prices.csv')
