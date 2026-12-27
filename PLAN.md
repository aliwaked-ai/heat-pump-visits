# Analysis plan, written on 27 December 2026 at 07:44, before the meter data were opened

Question: how much electricity does an expert visit to a heat pump save, at which hours, and what is that worth to the power system?

1. Data: HEAPO (Brudermueller et al. 2025), 15-minute meter readings of homes with heat pumps in the canton of Zurich, summed to three-hour steps (UTC).
2. Visited homes: group "treatment" with readings before and after the visit. Comparison homes: group "control", each with a made-up visit date drawn at random (fixed seed) from the real visit dates.
3. A home counts if it has at least 90 days on each side of the date, of which at least 30 heating days (24-hour mean below 10 degrees), and never fed solar power into the grid.
4. For every home, side and three-hour block of the day: use = a + b * cold + c * cold^2, where cold = degrees below 16 in the last 24 hours. Both curves are applied to the same weather year (2016, the year of the power system model). Saving = before minus after.
5. Homes whose yearly use changes by more than half are left out in both groups (new car, solar roof, empty home).
6. Main result: mean saving of visited homes minus mean saving of comparison homes, per year and per step. 95% interval from 2,000 random redraws of the homes.
7. Value: saving in each step times what one MWh costs the system in that step (least-cost model, 2040, five countries). Compared with (a) the same yearly saving spread evenly, (b) spread like the use of heat pumps.
8. Checks: other seeds for the made-up dates; heating limit 14 and 18 degrees; homes with solar power included; median and 10% trimmed mean; visits before September 2022 only; visited homes with a made-up date one year before the visit; 13 other versions of the power system.
9. If the interval of the yearly saving includes zero, the result is "no measurable saving" and is reported as such.

## Changed on 27 December 2026 at 07:54, still before the meter data were opened

- Step 4 uses single hours of the day instead of three-hour blocks, and adds one constant for Saturdays and one for Sundays. Reason: the Swiss TIMES model (STEM) works with 288 typical hours a year (four seasons, working day, Saturday and Sunday, 24 hours), so the result can be entered there directly.
- One more power system in the checks: hydrogen plants that may buy electricity in cheap hours and sell hydrogen for 100 EUR/MWh.
- One more question: does the smart meter find the right homes? Visited homes above and below the median yearly use before the visit, each compared with the comparison homes on the same side of that value (Weigert et al. 2022 found the saving only above the median, with monthly data).
- Better comparison: each visited home is compared with ten random homes without a visit, at the same date and over the same months (before: every comparison home got a made-up date, so the two groups could have covered different winters, for example 2022/23 with its high prices). The 95% interval comes from redrawing the visited homes, each with its ten comparison homes.
- Corrected after reading the data set's own loader: solar homes are marked in the table of homes (the 15-minute files hold no feed-in), homes with more than one visit are left out, and where the total is missing it is heat pump plus other use.
- The time of these last two changes: 07:56, the meter data were still not here.

## Test before the real data, 27 December 2026, 08:10

On made-up homes with a known saving of 840 kWh a year (87 visited homes that pass the rules), saving.py finds 748 kWh, 95% interval 622 to 880. With homes that had no visit in the role of the visited homes it finds -39 kWh, plus or minus 93, so no saving where there is none.

## The data arrived, 27 December 2026, 12:55

- 13:02, after counting homes and before looking at any saving: a visited home is used only if ten comparison homes exist. Three homes visited in February 2020 have only one, three and four homes with enough readings before and after that date, so they are left out.
- The daily files confirm the solar mark: no home without it ever fed power into the grid.

## After the main result was seen, 13:04

Main result: 91 kWh a year (95% interval -279 to 468). By rule 9 this is "no measurable saving". One question is added now, with its rule written before its answer was seen: the visit reports say which settings the consultant changed. Do homes save where (a) the heating curve was lowered during the visit, or (b) any setting was changed (heating curve, heating limit, night setback switched off, hot water temperature, circulation pump)? Same homes, same comparison homes, same interval. This is a second look at the same data and is reported as such.

13:07, after the planned split by date was seen (visits before September 2022: -276 kWh, -727 to 129; from September 2022: 542 kWh, -13 to 1183): the homes without a visit used 1,011 kWh less in the windows around the early visits, probably because of the price jump in autumn 2022. This could hide an effect of the early visits. Added check, rule written before its answer was seen: the same measurement with all readings from 1 September 2022 on removed.

13:14, after the test with a date one year too early was seen (-370 kWh, -827 to 75): the use of the visited homes may have been rising in the year before the visit, compared with the other homes. Added check, rule written before its answer was seen: only readings from the 365 days before and the 365 days after the visit.

13:25, after the factor for heat pumps was known (1.71 for Switzerland): the same factor with monthly mean prices (1.57), to see how much of it the season alone explains.

14:43, while checking the text of the draft paper sentence by sentence:

- The median and the 10% trimmed mean from step 8 had been planned but not reported. They are now in checks.py: median -14 kWh (-397 to 376), mean without the top and bottom 10% of the homes 51 kWh (-245 to 348). Both agree with the main result.
- A reason given above was not exact. Swiss household tariffs did not jump in autumn 2022. The national campaign for saving energy began on 31 August 2022, and the higher tariffs for 2023 were published on 6 September 2022. The date used in the check stays the same.

16:25, after the scripts had run out of memory on a laptop: system.py now hands the problem to the solver without writing it to a file first, and saving.py no longer keeps the readings of all homes in memory. The savings are the same to the last digit, the prices differ by at most 0.04 EUR per MWh, and no reported number changes.
