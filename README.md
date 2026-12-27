# Does an expert visit make heat pumps use less electricity?

Smart meters can show which homes with a heat pump use a lot. An energy consultant can then visit these homes and correct the settings. This test asks what such a visit saves, at which hours, and what an energy system model should take from it. It uses open 15-minute meter readings from the canton of Zurich ([HEAPO](https://zenodo.org/records/15056919)) and a small model of the power systems of Switzerland and four neighbouring countries around 2040. The write-up is in [paper.pdf](paper.pdf). It is a draft and has not been peer reviewed.

**Short answer:** 78 visited homes used 620 kWh a year less after the visit (5.2%, in equal weather). Homes without a visit used 528 kWh less over the same months. What remains for the visit is 91 kWh, with a 95% interval from -279 to 468, so no saving can be shown.

![Saving per home, and value of a megawatt-hour by hour of use](figure.png)

*Left: electricity saved per home and year, with 95% intervals and the number of visited homes. Right: value of one megawatt-hour by the hours in which it is used, compared with a constant demand in Switzerland. Dots are the main version of the power system, bars the range over 15 versions.*

## Results

| | kWh per home and year | 95% interval |
|---|---|---|
| Visited homes, before minus after | 620 | 303 to 925 |
| Homes without a visit, same months | 528 | 334 to 735 |
| **Effect of the visit** (`the visit alone` in the files) | **91** | **-279 to 468** |
| Second method (daily totals, all other homes) | 118 | -194 to 441 |
| Median of the homes | -14 | -397 to 376 |
| Mean without the top and bottom 10% of the homes | 51 | -245 to 348 |
| With solar homes | 269 | -67 to 622 |
| Readings until August 2022, before the national savings campaign and the higher tariffs for 2023 | -147 | -578 to 262 |
| Visits before September 2022 | -276 | -725 to 137 |
| Visits from September 2022 | 542 | -41 to 1188 |
| One year before and one year after only | 245 | -143 to 616 |
| 55 homes where the consultant changed a setting | 38 | -399 to 492 |
| 46 of these, where it was the heating curve | 170 | -295 to 664 |
| Homes above the median use | -180 | -815 to 455 |
| Homes below the median use | 395 | 56 to 724 |

- An [earlier study](https://doi.org/10.1016/j.enpol.2022.113156) of 41 visited homes reported a saving of 1,805 kWh (15.2%) for homes above the median use and advised to choose homes by their use. That saving does not appear here.
- With 78 homes, a saving of 4.6% would have been found with a probability of 80%. For 3% one would need 182 visited homes.
- A megawatt-hour saved at heat pumps is worth 1.7 times a megawatt-hour of constant demand in Switzerland, and 1.5 to 1.8 times in 15 versions of the power system. Most of this is the season: monthly mean prices already give 1.57.
- All homes without a visit and 75 of the 78 visited homes had entered data in the utility's online portal, which gives advice in return. So this is what a visit adds to such advice.

`checks.csv` has every check, `results.csv` the main numbers, `uses.csv` the worth by kind of use. `module_entry.csv` gives the saving with its interval and the price in five countries for 288 typical hours a year (four seasons, three kinds of day, 24 hours), the time steps of the Swiss TIMES model.

## Method

- **Same weather:** for each home, hour of the day and side of the visit, a regression gives the use as a function of the cold over the last 24 hours. Both sets of curves are applied to the weather of 2016.
- **Same months:** each visited home is compared with ten random homes without a visit, with the same date and the same months of data.
- **Which homes:** at least 90 days of readings before and after the visit, 30 of them below 10 °C, no solar panels, and no change in yearly use of more than half.
- **Prices:** a least-cost model in PyPSA with 2,928 steps of three hours. It builds solar, wind, batteries and gas plants for demand around 2040. How much solar and wind fits into each country is an assumption (`top` in `system.py`). Solving it again with less heat pump use or with data centres in Switzerland changes the total cost by what the prices say, within 2% (`solve_again.py`).

## Run it

```
pip install -r requirements.txt
python system.py        # the power system, one to three minutes, downloads its data, needs 1 GB of free memory
python saving.py        # the saving of each home, three to eight minutes, needs heapo_data.zip (458 MB) in this folder
python value.py         # prints the result, writes results.csv and module_entry.csv
```

The meter data are not included. Download `heapo_data.zip` from [Zenodo](https://zenodo.org/records/15056919) and do not unpack it. The prices are included (`prices.csv`), so the last two scripts also run without the first.

For the checks and the figure:

```
python system.py all                                               # 15 power systems, about half an hour
python solve_again.py                                              # do the prices hold for larger changes? about five minutes
mkdir checks
python saving.py solar=1 out=checks/solar.npz                      # each a few minutes
python saving.py until=2022-08-31 out=checks/until_august_2022.npz
python saving.py window=365 out=checks/one_year.npz
python saving.py shift=365 out=checks/one_year_early.npz
python saving.py pretend=1 seed=11 out=checks/no_visit.npz
python saving.py seed=2 out=checks/seed2.npz                       # and seed3, warm14, warm18
python second_way.py
python checks.py
python figure.py
```

## What changed along the way

[PLAN.md](PLAN.md) holds the plan, written before the meter data were opened, and every later change with its time. Three checks were added after the main result was known: homes with changed settings, readings until August 2022, and one year on each side. The factor with monthly mean prices was added at the end.

## Limits

- The visited homes ordered the visit. In the test with a date one year too early, their use rises by 370 kWh compared with other homes (interval -75 to 827). If this rise was real and would have gone on, the visit saved more than measured here. If it was a passing peak, it saved less.
- The data cannot say what the online advice saves, or whether residents changed the settings back.
- The splits by use, date and settings use small groups.
- The power system has one node per country, one weather year and no trade beyond the five countries.

## Credits

Meter data: Brudermueller, Fleisch, González Vayá and Staake, *HEAPO* (2025), CC BY 4.0, [doi:10.1145/3679240.3734637](https://doi.org/10.1145/3679240.3734637). Demand, weather, hydropower and lines: [Dispa-SET](https://github.com/energy-modelling-toolkit/Dispa-SET), European Commission, EUPL 1.2. Costs: [technology-data](https://github.com/PyPSA/technology-data) by the PyPSA developers. Efficiency of heat pumps: [Ruhnau et al. 2019](https://doi.org/10.1038/s41597-019-0199-y).

The code and the text were written with AI assistance (Claude).
