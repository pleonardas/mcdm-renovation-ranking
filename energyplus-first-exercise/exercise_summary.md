# EnergyPlus first exercise: wall insulation retrofit on a single family house

## Purpose

This is a deliberately small first exercise, not research. One model, one changed parameter, one number out. The output is an annual energy saving that will later be used as one criterion in a multi-criteria decision matrix, so the closing section lists what would need care before that number is used that way.

## Model

Source model is `House-2FurnaceAC-SequentialLoad.idf` from the EnergyPlus 26.1.0 example file set at `~/Applications/EnergyPlus-26.1.0/ExampleFiles/`.

It is a single family house with three thermal zones: a conditioned LIVING ZONE, an unconditioned GARAGE ZONE and an unconditioned ATTIC ZONE. Total building floor area is 456.05 m2, of which 185.83 m2 is conditioned. Heating is two natural gas furnaces (`Coil:Heating:Fuel`, constant burner efficiency 0.80) and cooling is two single speed DX coils. Thermostat is a constant dual setpoint at 21.1 C heating and 23.9 C cooling with no setback. Windows are double clear 3 mm with a 6 mm air gap, window to wall ratio 14.25 percent. Capacities are autosized in both runs.

It was chosen over the other residential examples because it is the simplest of them: no AirflowNetwork, no EMS, no multi speed coils, and it already requests `Output:Table:SummaryReports, AllSummary`. Its `Site:Location` is Chicago, so the bundled Chicago O'Hare TMY3 file was the model's own climate and the natural first run.

## Weather

The same two IDF files were run against two weather files, so there are four simulations in total and two comparison tables.

Primary: `LTU_VL_Vilnius.Intl.AP.267300_TMYx.2011-2025.epw`, Vilnius International Airport, WMO 267300, downloaded from climate.onebuilding.org. TMYx assembled from 2011 to 2025 records, so it is a more recent compilation than a classic TMY3. Annual mean dry bulb 8.27 C, 3878 heating degree days to base 18.3 C.

Secondary: `USA_IL_Chicago-OHare.Intl.AP.725300_TMY3.epw`, bundled with EnergyPlus. Annual mean dry bulb 9.99 C, 3601 heating degree days to base 18.3 C.

Both are heating dominated, which is what a fabric retrofit story needs. Vilnius is the colder of the two and it is the climate relevant to the intended research context, so it carries the headline numbers. Chicago is retained because it was the first run, because it is the model's own site, and because having the identical building under two climates is itself a useful result.

Two consequences of running a Chicago model under a Lithuanian weather file are worth stating rather than hiding. EnergyPlus emits a warning that the weather file location overrides the IDF `Site:Location` object, latitude difference 12.86 degrees, so the solar geometry used in the Vilnius runs is correctly that of Vilnius at 54.64 N and not that of Chicago. The `SizingPeriod:DesignDay` objects, however, are not overridden and remain the Chicago ones, so autosizing in the Vilnius runs was carried out on a Chicago winter design day of -17.3 C. That happens to sit between the Vilnius 99.6 percent and 99 percent heating design values of -18.4 C and -15.2 C given in the EPW header, so it is a reasonable stand-in, but a rigorous study would replace the design days along with the weather file.

## Setup edits applied identically to both runs

Two edits were made to the example file before anything was compared. Both are applied to `baseline.idf` and `variant.idf` in exactly the same way, so neither can contribute to the difference between them. Both are marked with `EXERCISE EDIT` comments inside the IDF files.

The three original single day run periods (Jan14, May14, Jul07) were replaced by one full year run period, because the exercise needs annual totals and the example file as shipped only simulates three days.

`OutputControl:Table:Style` was changed from `HTML` to `CommaAndHTML`, so that `eplustbl.csv` is written alongside `eplustbl.htm` and the comparison script can parse the results without scraping HTML.

## The one change

Object changed: the `Construction` named `EXTWALL:LIVING`, which is the exterior wall of the conditioned living zone. It is used by four surfaces (LIVING:NORTH, LIVING:EAST, LIVING:SOUTH, LIVING:WEST) with a combined gross area of 119.77 m2, of which 27.87 m2 is window, leaving about 91.9 m2 of opaque wall.

Before: `A1 - 1 IN STUCCO` (25.4 mm, k = 0.692 W/m-K) then `CB11` concrete block (203.2 mm, k = 1.048 W/m-K) then `GP01` gypsum board (12.7 mm, k = 0.160 W/m-K). This wall carries no insulation layer at all in the shipped example.

After: one insulation layer inserted between the concrete block and the gypsum board. The material used is `IN02`, which is already defined in the same file and already used in the interior walls, so the change adds no new objects. `IN02` is 90.1 mm thick with k = 0.043 W/m-K, giving an added thermal resistance of 2.10 m2K/W. This represents about 90 mm of internal insulated lining, an ordinary retrofit measure.

Layers before: stucco / CB11 / GP01. Layers after: stucco / CB11 / IN02 / GP01.

Resulting U value, taken from the Envelope Summary table of each run rather than computed by hand: 2.176 W/m2K in the baseline, 0.391 W/m2K in the variant, both with surface films. That is an 82.0 percent reduction in wall U value.

Nothing else differs. Stripping comment lines, `diff baseline.idf variant.idf` is two lines: `GP01` moves from layer 3 to layer 4 and `IN02` becomes layer 3. The garage wall construction `EXTWALL:GARAGE`, the roof, the ceiling and the windows are untouched.

## Results

All four runs completed with zero severe and zero fatal errors, 8760 hours simulated each, roughly 8 seconds of run time each.

### Vilnius, primary

| Quantity | Baseline | Variant | Saving | Saving |
| --- | --- | --- | --- | --- |
| Heating, natural gas | 20989 kWh (75.56 GJ) | 8744 kWh (31.48 GJ) | 12244 kWh | 58.3 % |
| Cooling, electricity | 2167 kWh (7.80 GJ) | 2422 kWh (8.72 GJ) | -256 kWh | -11.8 % |
| Fans, electricity | 1331 kWh (4.79 GJ) | 1028 kWh (3.70 GJ) | 303 kWh | 22.8 % |
| Total site energy | 28853 kWh (103.87 GJ) | 16558 kWh (59.61 GJ) | 12294 kWh | 42.6 % |

Total source energy is 171.55 GJ baseline against 123.21 GJ variant, a 28.2 percent reduction.

Per conditioned floor area, heating gas falls from 112.9 kWh/m2 to 47.1 kWh/m2.

The headline numbers for the decision matrix are therefore 12244 kWh per year of gas saved for heating, or 12294 kWh per year of total site energy, which is a 42.6 percent site energy reduction.

Note the sign of the cooling row. In Vilnius the variant uses 256 kWh per year more cooling electricity, not less. The insulation reduces the wall's ability to dump internal and solar gains outward in summer, and in a climate where the cooling load is small and almost entirely gain driven that outweighs the reduction in inward conduction. The penalty is about two percent of the total saving and does not threaten the result, but it is a real effect and it should be reported rather than smoothed over.

### Chicago, secondary

| Quantity | Baseline | Variant | Saving | Saving |
| --- | --- | --- | --- | --- |
| Heating, natural gas | 15119 kWh (54.43 GJ) | 6414 kWh (23.09 GJ) | 8706 kWh | 57.6 % |
| Cooling, electricity | 3592 kWh (12.93 GJ) | 3547 kWh (12.77 GJ) | 44 kWh | 1.2 % |
| Fans, electricity | 1264 kWh (4.55 GJ) | 1036 kWh (3.73 GJ) | 228 kWh | 18.0 % |
| Total site energy | 24342 kWh (87.63 GJ) | 15358 kWh (55.29 GJ) | 8983 kWh | 36.9 % |

Total source energy is 164.14 GJ baseline against 127.02 GJ variant, a 22.6 percent reduction. Per conditioned floor area, heating gas falls from 81.4 kWh/m2 to 34.5 kWh/m2.

In both climates the source energy reduction is smaller in percentage terms than the site energy reduction, because the saving falls almost entirely on natural gas, which carries a site to source factor of 1.084 while electricity carries 3.167.

### What the climate swap shows

Same building, same single change, two weather files. Heating demand is 39 percent higher in Vilnius than in Chicago, and the absolute saving is 41 percent larger, but the percentage saving on heating barely moves, 58.3 against 57.6. That is the expected signature of a conduction measure: it scales with the driving temperature difference, so a colder climate multiplies the kWh while leaving the fraction of the fabric loss removed almost unchanged.

The 39 percent heating increase deserves a second look, because heating degree days to base 18.3 C rise only 7.7 percent between the two files, from 3601 to 3878. The gap is solar. Global horizontal irradiation over October to March is 424 kWh/m2 at Chicago against 195 kWh/m2 at Vilnius, so Vilnius receives about 46 percent of Chicago's winter solar. Less passive gain raises the balance point, which means the heating system works over a much larger effective degree hour total than the base 18.3 figure suggests. Degree days alone would have mispredicted this comparison, which is a useful reminder of why the simulation is being run at all.

## Sanity assessment

The direction and the rough size are right, and the delta is explainable from first principles rather than accepted on trust.

A steady state degree hour check, computed for the Chicago run: the change in wall U value is 1.785 W/m2K over about 91.9 m2 of opaque wall. Multiplied by the heating degree hours of the actual weather file, the reduction in wall conduction would be 14176 kWh of delivered heat at a balance point of 18.3 C, 11478 kWh at 15.5 C and 8553 kWh at 12 C. The simulation delivers 8706 kWh of gas saved, which at 0.80 burner efficiency is 6965 kWh of delivered heat, implying an effective balance point near 10 to 11 C. That is plausible for this house, which has 11.03 GJ of lighting and 4.68 GJ of equipment as internal gains into 185.8 m2 plus south facing glazing, and it means the simulated saving sits sensibly below the crude steady state upper bound rather than above it. If the simulated number had exceeded the 18.3 C bound it would have been wrong.

The Vilnius delta was not hand checked in the same detail, but it is directionally consistent with the colder climate and it passes the same bound. The identical 164.0 W/K change in wall UA against the 93061 heating degree hours of the Vilnius file gives an upper bound of 15262 kWh of delivered heat, and the simulated 12244 kWh of gas saved is 9795 kWh delivered, again comfortably inside it. It sits at 64 percent of the bound against 49 percent for Chicago, which is what the weaker Vilnius winter solar predicts: less passive gain means a higher balance point and therefore more of the theoretical conduction saving actually realised.

The cooling results in both climates are a good sign of internal consistency. In Chicago cooling falls 1.2 percent, in Vilnius it rises 11.8 percent from a much smaller base. Both are small absolute numbers and both have the same explanation: the insulation slightly reduces inward summer conduction while also slightly trapping internal and solar gains, and which of the two dominates depends on how warm the outdoor air is relative to the room. A large cooling swing in either direction would have suggested something else changed.

The fan saving, 18 percent in Chicago and 22.8 percent in Vilnius, is not an independent measure. It follows from the furnaces running fewer hours and being autosized smaller in the variant. It is real output but it is the same physical effect counted again.

The heating saving of 57.6 percent in Chicago and 58.3 percent in Vilnius is high for a single measure, and the reason is a property of this model rather than of insulation retrofits in general. The baseline wall is genuinely uninsulated at U = 2.18 W/m2K, while the ceiling is already heavily insulated (`IN05`, 245.8 mm at k = 0.043, roughly R 5.7 m2K/W). The walls were the weak link by a wide margin, so fixing them removes a disproportionate share of the loss.

More importantly, the model contains no infiltration and no mechanical outdoor air at all. There is no `ZoneInfiltration`, no `ZoneVentilation`, no `DesignSpecification:OutdoorAir` and no AirflowNetwork anywhere in the file. Air change heat loss, which in a real uninsulated house of this vintage would be a large and insulation independent part of the heating load, is simply absent from the denominator. That inflates the percentage saving. A real house of this description would show a smaller percentage even with the same absolute conduction saving.

Verdict: the absolute saving is physically plausible and consistent with a hand check, the percentage is plausible for this particular model but should not be quoted as a general figure for wall insulation retrofits.

## Rerun instructions

Everything lives in this folder. Only the Python standard library is needed, so no virtual environment was created.

Full rerun of both Vilnius simulations plus the comparison table:

```bash
cd energyplus-first-exercise
python3 run_comparison.py
```

Reparse existing results without rerunning EnergyPlus:

```bash
python3 run_comparison.py --report
```

The same two things for Chicago:

```bash
python3 run_comparison.py --climate chicago
python3 run_comparison.py --climate chicago --report
```

The four EnergyPlus commands the script issues, if they are ever wanted directly:

```bash
~/Applications/EnergyPlus-26.1.0/energyplus -w weather/LTU_VL_Vilnius.Intl.AP.267300_TMYx.2011-2025.epw -d out_baseline_vilnius -r baseline.idf
~/Applications/EnergyPlus-26.1.0/energyplus -w weather/LTU_VL_Vilnius.Intl.AP.267300_TMYx.2011-2025.epw -d out_variant_vilnius -r variant.idf
~/Applications/EnergyPlus-26.1.0/energyplus -w ~/Applications/EnergyPlus-26.1.0/WeatherData/USA_IL_Chicago-OHare.Intl.AP.725300_TMY3.epw -d out_baseline -r baseline.idf
~/Applications/EnergyPlus-26.1.0/energyplus -w ~/Applications/EnergyPlus-26.1.0/WeatherData/USA_IL_Chicago-OHare.Intl.AP.725300_TMY3.epw -d out_variant -r variant.idf
```

## File inventory

| Path | What it is |
| --- | --- |
| `baseline.idf` | the example house plus the two neutral setup edits |
| `variant.idf` | identical except `IN02` inserted into `EXTWALL:LIVING` |
| `run_comparison.py` | the driver, defaults to Vilnius, `--climate chicago` for the other |
| `weather/LTU_VL_Vilnius.Intl.AP.267300_TMYx.2011-2025.epw` | the Vilnius weather file, kept with the project because it is not bundled with EnergyPlus |
| `comparison_vilnius.csv` | the Vilnius result table, machine readable |
| `comparison_chicago.csv` | the Chicago result table, machine readable |
| `out_baseline_vilnius/`, `out_variant_vilnius/` | Vilnius run output |
| `out_baseline/`, `out_variant/` | Chicago run output |
| `exercise_summary.md` | this file |

The four output folders in this folder hold only `eplustbl.csv`, the summary tables the script parses, and `eplusout.err`, the run log. The full raw output of each run, including `eplustbl.htm` for browsing and the multi megabyte `.eso` and `eplusout.csv` timestep files, is not carried in the repository. Rerunning any case regenerates the full set into the corresponding folder.

The Chicago weather file is not copied into `weather/` because it ships with EnergyPlus and the script points at the bundled copy. The Vilnius file is copied in, because it does not.

## What needs care before this number enters a decision matrix

The number is a simulated difference for one archetype, one typical meteorological year per climate and one measure. It is not a measured saving and it carries no uncertainty band. Any MCDM weighting scheme will treat it as an exact value, which is false precision if the other criteria in the matrix carry ranges. If uncertainty matters elsewhere in the matrix it should be represented here too, at minimum by rerunning across a plausible range of insulation conductivity and across more than one weather year. The two climate runs are a first crude step in that direction, but a Chicago run and a Vilnius run are two different questions rather than two samples of the same one, so they do not by themselves constitute an uncertainty range for either.

Site energy adds natural gas kWh and electricity kWh at one to one, which is a thermodynamic convenience and not a cost or a carbon figure. If the criterion is meant to stand for operating cost or emissions, use source energy or apply fuel specific price and emission factors. The two framings do not even agree on the percentage here: for Vilnius, 42.6 percent on site energy against 28.2 percent on source energy, and for Chicago 36.9 against 22.6.

Decide once whether the criterion is the absolute saving in kWh per year or the percentage saving, and use the same one for every alternative in the matrix. The percentage is scale free and comparable across buildings of different size, the absolute figure is what multiplies against a tariff for a payback calculation. Mixing them across rows of the same matrix silently reweights the alternatives.

Do not enter heating saving, total site energy saving and fan saving as separate criteria. They are strongly correlated outputs of the same physical change, and including more than one of them double counts the same effect and inflates the weight of energy relative to cost, comfort or disruption.

The criterion needs an explicit direction and normalization when it goes into COPRAS, TOPSIS or WASPAS. It is a benefit criterion, larger is better, and it should be normalized against the same reference for every alternative, which means every alternative must be simulated on the same baseline model and the same weather file. A saving computed against a different baseline is not comparable.

Finally, the model omits infiltration entirely, so this criterion systematically favours fabric conduction measures over airtightness measures. If the decision matrix will ever compare an insulation option against an airtightness or ventilation option, the model must be given an infiltration object first, otherwise the comparison is rigged before any weighting is applied.
