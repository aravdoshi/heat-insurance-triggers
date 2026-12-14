# To what extent do temperature-triggered parametric heat insurance schemes for low-income labourers pay on humid-danger days measured by wet-bulb temperature during April to June from 1991 to 2025 across eight cities in India?

This repository includes the code, data and results of a back-test of temperature-triggered parametric heat insurance in eight Indian cities in the months of April-June, from 1991-2025.

Key definition: A humid-danger day is an April–June day with daily maximum wet-bulb temperature of 28°C or more. 

Parametric heat insurance schemes automatically pay informal workers after the daily maximum temperature goes over a certain threshold. Also, a payout needs two consecutive days above the threshold. This project includes code that checks how often the temperature-triggered schemes pay out on humid-danger days. It also analyses trends in the number of humid-danger days across the 35 years, and finally suggests a scheme that uses a wet-bulb trigger under the same budget and has the potential to be a better scheme, and analyses it.

## Key Findings
| City | Threshold (°C) | Summers paid (of 35) | Humid-danger days | Missed by trigger | Miss rate | Humid-danger days, trend per decade | Summer max temp, trend per decade |
|---|---|---|---|---|---|---|---|
| Ahmedabad | 43.72 | 4 | 348 | 348 | 100.0% | +4.1 | −0.01°C |
| Barmer | 45 | 14 | 90 | 90 | 100.0% | +1.6 | +0.18°C |
| Udaipur | 41.5 | 20 | 0 | 0 | – | 0 | +0.01°C |
| Anand | 43 | 9 | 396 | 389 | 98.2% | +5.7 | −0.07°C |
| Delhi | 45.27 | 4 | 297 | 297 | 100.0% | +2.2 | −0.07°C |
| Surat | 36.7 (est.) | 4 | 197 | 197 | 100.0% | +2.9 | +0.16°C |
| Vadodara | 43.8 (est.) | 4 | 367 | 366 | 99.7% | +4.8 | 0.00°C |
| Surendranagar | 43.8 (est.) | 10 | 175 | 175 | 100.0% | +2.4 | −0.01°C |

Note: The published thresholds include Mahila Housing Trust heat insurance (Ahmedabad, Delhi) and SEWA heat insurance (Barmer, Udaipur, Anand). "est." = estimated by matching the percentile of a published threshold from the same scheme.

- The results showed that 98-100% of humid-danger days in every city having them were missed across the 35 years of data by the temperature triggers.
- The unfairness of the schemes was shown when Udaipur was paid in the most summers (20 of them) but had 0 humid-danger days, while cities with a large number of humid-danger days (Ahmedabad, Vadodara, Anand, etc) had only 4-9 summers paid. This shows that the current payouts do not follow humid-danger days.
- The number of humid-danger days increased in all 7 cities having them. This was statistically significant in all 7 (p < 0.05). On the other hand, the average summer maximum temperature did not display any significant trend (p > 0.05).
- 84.5 - 98.9% of the humid-danger days in the 6 inland cities had humid-danger in at least a single working hour (09:00 - 18:00). Surat, a coastal city, had only 46.2%.

All the findings and results are available in the CSV files in this repository. Main results are available in [`results.csv`](results.csv). Furthermore, an upcoming paper will explain the robustness checks, limitations and the other results obtained.

**Important Limitations** 
- ERA5 is a reanalysis that is gridded with around 31 km resolution. It may be different from data that insurers use. Also, three thresholds were estimated, and the published ones are mostly from news reports. The organizations conducting the schemes have been emailed to confirm as well. 

## How to run
1. Install the libraries: `pip install -r requirements.txt`
2. Run the analysis: `python heat.py`.

The algorithm will download all data needed in the first run. It will download the daily data (`<City>.csv`) and hourly April–June data (`hourly/<City>_<year>.csv`). Note that this may take around 30 minutes. After the data has been downloaded, the next runs use the same data. If the Open-Meteo server is busy (HTTP 429), the code waits 60 seconds and retries. The number of retries is set by `MAX_TRIES`, which is there at the top of `heat.py`.

## Files
| File | Contents |
|---|---|
| `heat.py` | Analysis code: main analysis and robustness checks |
| `Ahmedabad.csv` … `Surendranagar.csv` | Daily data per city: date, max temperature, max wet-bulb |
| `hourly/` | Hourly temperature and wet-bulb, April–June of each year, per city |
| `results.csv` | Main results for all cities |
| `thresholds.csv` | Threshold used for each city, published or estimated, and its percentile |
| `validation_ahmedabad.csv` | Back-test of Ahmedabad's rule in 2024 and 2025, compared with real payouts |
| `check1_…` to `check6_…csv` | Robustness check results |
| `Ahmedabad.png` … `Surendranagar.png` | Humid-danger days per summer, per city |
| `requirements.txt` | Python libraries needed |
| `LICENSE` | MIT License (code only) |

## Data source and credit
[Weather data by Open-Meteo.com](https://open-meteo.com/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The underlying reanalysis is ERA5 from the Copernicus Climate Change Service (C3S). See Open-Meteo's [licence page](https://open-meteo.com/en/licence) for the Copernicus licence.

Only the daily maximum wet-bulb temperature and daily maximum temperature from 1991-2025 were downloaded. Hourly temperature and wet-bulb temperature were downloaded for the months of April-June from 1991-2025. The columns were then renamed as well.

## Use of AI
Claude (Anthropic) was used to check the logic of the code, and cleaned the code by rephrasing comments and variable, constant names for better clarity. Also, Claude suggested the download retry-logic. Finally, Claude helped draft the tables in this README. 

## Licence 
Code: [MIT License](LICENSE). Data: CC BY 4.0 (Open-Meteo) and the Copernicus licence, not MIT.

## Author
Arav Doshi · [GitHub](https://github.com/aravdoshi?tab=repositories)





