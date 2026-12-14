import os
import time
import numpy as np
import pandas as pd
from scipy.stats import linregress, percentileofscore
import matplotlib.pyplot as plt
from urllib.error import HTTPError

DANGER = 28                 # wet-bulb (°C) at or above which a day counts as humid-dangerous
WORK_START, WORK_END = 9, 18   # working hours used in Check 6 (09:00-18:00)
MAX_TRIES = 20             # download attempts if the server is busy (60 seconds apart)

coords = {
    'Ahmedabad':     (23.03, 72.58),
    'Barmer':        (25.75, 71.39),
    'Udaipur':       (24.58, 73.71),
    'Anand':         (22.56, 72.95),
    'Delhi':         (28.61, 77.21),
    'Surat':         (21.17, 72.83),
    'Vadodara':      (22.31, 73.18),
    'Surendranagar': (22.73, 71.64),
}


# Downloading

def download_csv(url, label):
    """Download an Open-Meteo CSV, retrying up to MAX_TRIES times if the server is busy (HTTP 429)."""
    for attempt in range(MAX_TRIES):
        try:
            return pd.read_csv(url, skiprows=3)
        except HTTPError as err:
            if err.code == 429 and attempt < MAX_TRIES - 1:
                print(f"{label}: server busy, waiting 60 seconds (attempt {attempt + 1} of {MAX_TRIES})")
                time.sleep(60)
            else:
                raise


def load_city(name, lat, lon):
    """Daily max temperature and max wet-bulb, 1991-2025. Saved to <name>.csv after the first download."""
    filename = f"{name}.csv"
    if os.path.exists(filename):
        df = pd.read_csv(filename)
        if len(df.columns) != 3:      # broken file: delete it and download again
            os.remove(filename)
    if not os.path.exists(filename):
        url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date=1991-01-01&end_date=2025-12-31&daily=temperature_2m_max,wet_bulb_temperature_2m_max&timezone=Asia%2FKolkata&models=era5&format=csv"
        df = download_csv(url, name)
        df.columns = ['date', 'tmax', 'wb']
        df.to_csv(filename, index=False)
        time.sleep(5)                 # pause between downloads so the server isn't overloaded
    df.columns = ['date', 'tmax', 'wb']
    df['date'] = pd.to_datetime(df['date'])
    df['dangerous'] = df['wb'] >= DANGER
    df['month'] = df['date'].dt.month
    df['year'] = df['date'].dt.year
    return df


def load_hourly_summer(name, lat, lon, year):
    """Hourly temperature and wet-bulb for April-June of one year. Saved in the 'hourly' folder."""
    os.makedirs('hourly', exist_ok=True)
    filename = f"hourly/{name}_{year}.csv"
    if os.path.exists(filename):
        h = pd.read_csv(filename)
        if len(h.columns) != 3:
            os.remove(filename)
    if not os.path.exists(filename):
        url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={year}-04-01&end_date={year}-06-30&hourly=temperature_2m,wet_bulb_temperature_2m&timezone=Asia%2FKolkata&models=era5&format=csv"
        h = download_csv(url, f"{name} {year}")
        h.columns = ['time', 't', 'wb']
        h.to_csv(filename, index=False)
        time.sleep(5)
    h.columns = ['time', 't', 'wb']
    h['time'] = pd.to_datetime(h['time'])
    return h


def summer_tmax(df):
    """April-June daily max temperatures."""
    return df[(df['month'] >= 4) & (df['month'] <= 6)]['tmax']


# Main analysis

def analyse_city(name, df, threshold):
    df['hot'] = df['tmax'] > threshold
    df['pays'] = df['hot'] & df['hot'].shift(1, fill_value=False)
    df['missed'] = df['dangerous'] & ~df['pays']
    summer = df[(df['month'] >= 4) & (df['month'] <= 6)].copy()

    dangerous_days = summer['dangerous'].sum()
    missed_days = summer['missed'].sum()
    paid_days = summer['pays'].sum()
    miss_rate = round(missed_days / dangerous_days * 100, 1) if dangerous_days > 0 else None
    summers_paid = summer.loc[summer['pays'], 'year'].nunique()

    # Trend in humid-danger days per summer
    yearly = summer.groupby('year')['dangerous'].sum()
    fit = linregress(yearly.index, yearly.values)

    # Trend in average summer max temperature (what the insurance measures)
    yearly_tmax = summer.groupby('year')['tmax'].mean()
    fit_tmax = linregress(yearly_tmax.index, yearly_tmax.values)

    plt.bar(yearly.index, yearly.values)
    plt.title(f'Dangerous days per summer in {name}')
    plt.xlabel('Year')
    plt.ylabel('Dangerous days')
    plt.savefig(f'{name}.png')
    plt.close()

    # Same-budget wet-bulb trigger: pays on days above the (budget + 1)-th highest summer wet-bulb
    wb_trigger = summer['wb'].sort_values(ascending=False).iloc[paid_days]
    summer['wb_pays'] = summer['wb'] > wb_trigger
    wb_paid_days = summer['wb_pays'].sum()

    temp_dangerous_paid = (summer['pays'] & summer['dangerous']).sum()
    wb_dangerous_paid = (summer['wb_pays'] & summer['dangerous']).sum()

    # Worst years: the 7 summers with most humid-danger days (more if tied)
    cutoff = yearly.sort_values(ascending=False).iloc[6]
    worst = yearly[yearly >= cutoff].index
    temp_yearly_paid = summer.groupby('year')['pays'].sum()
    wb_yearly_paid = summer.groupby('year')['wb_pays'].sum()

    return {
        'city': name,
        'dangerous': dangerous_days,
        'missed': missed_days,
        'miss_rate': miss_rate,
        'paid_days': paid_days,
        'summers_paid': summers_paid,
        'trend_per_decade': fit.slope * 10,
        'r_squared': fit.rvalue**2,
        'p_value': fit.pvalue,
        'tmax_trend_per_decade': fit_tmax.slope * 10,
        'tmax_p_value': fit_tmax.pvalue,
        'wb_trigger': round(float(wb_trigger), 2),
        'wb_paid_days': wb_paid_days,
        'temp_dangerous_paid': temp_dangerous_paid,
        'wb_dangerous_paid': wb_dangerous_paid,
        'worst_years': len(worst),
        'temp_worst_paid': (temp_yearly_paid[worst] > 0).sum(),
        'wb_worst_paid': (wb_yearly_paid[worst] > 0).sum(),
    }


dfs = {}
for name, (lat, lon) in coords.items():
    dfs[name] = load_city(name, lat, lon)

# Estimated thresholds: same percentile as a published threshold from the same scheme
ahm_pct = percentileofscore(summer_tmax(dfs['Ahmedabad']), 43.72, kind='mean')
anand_pct = percentileofscore(summer_tmax(dfs['Anand']), 43, kind='mean')
print(f"Ahmedabad 43.72°C percentile: {round(float(ahm_pct), 2)}%")
print(f"Anand 43°C percentile: {round(float(anand_pct), 2)}%")

thresholds = {
    'Ahmedabad':     43.72,
    'Barmer':        45,
    'Udaipur':       41.5,
    'Anand':         43,
    'Delhi':         45.27,
    'Surat':         float(np.percentile(summer_tmax(dfs['Surat']), ahm_pct)),
    'Vadodara':      float(np.percentile(summer_tmax(dfs['Vadodara']), ahm_pct)),
    'Surendranagar': float(np.percentile(summer_tmax(dfs['Surendranagar']), anand_pct)),
}
print("Thresholds:", {k: round(float(v), 2) for k, v in thresholds.items()})

results = []
for name, th in thresholds.items():
    results.append(analyse_city(name, dfs[name], th))

table = pd.DataFrame(results)
for col, digits in [('trend_per_decade', 3), ('r_squared', 3), ('p_value', 6),
                    ('tmax_trend_per_decade', 3), ('tmax_p_value', 3)]:
    table[col] = table[col].round(digits)
print(table)
table.to_csv('results.csv', index=False)



# Robustness checks

def back_test(df, threshold, danger, days=2, at_or_above=False):
    """Back-test a temperature trigger against humid-danger days (April-June)."""
    df = df.copy()
    if at_or_above:
        df['hot'] = df['tmax'] >= threshold
    else:
        df['hot'] = df['tmax'] > threshold
    if days == 1:
        df['pays'] = df['hot']
    else:
        df['pays'] = df['hot'] & df['hot'].shift(1, fill_value=False)
    df['dangerous'] = df['wb'] >= danger
    df['missed'] = df['dangerous'] & ~df['pays']

    summer = df[(df['month'] >= 4) & (df['month'] <= 6)]
    dangerous_days = int(summer['dangerous'].sum())
    missed_days = int(summer['missed'].sum())
    return {
        'dangerous': dangerous_days,
        'missed': missed_days,
        'paid_days': int(summer['pays'].sum()),
        'miss_rate': round(missed_days / dangerous_days * 100, 1) if dangerous_days > 0 else None,
        'summers_paid': int(summer.loc[summer['pays'], 'year'].nunique()),
    }


# Check 1: danger cut-off of 26, 27 and 28 °C
check1 = []
for name, th in thresholds.items():
    for cutoff in [26, 27, 28]:
        check1.append({'city': name, 'cutoff': cutoff, **back_test(dfs[name], th, cutoff)})
check1 = pd.DataFrame(check1)
print("\nCheck 1: danger cut-off")
print(check1)
check1.to_csv('check1_danger_cutoff.csv', index=False)

# Check 2: ERA5 reading cooler than stations (thresholds lowered by 0-3 °C)
check2 = []
for name, th in thresholds.items():
    for shift in [0, 1, 2, 3]:
        check2.append({'city': name, 'shift': -shift, **back_test(dfs[name], th - shift, DANGER)})
check2 = pd.DataFrame(check2)
print("\nCheck 2: ERA5 shift")
print(check2)
check2.to_csv('check2_era5_shift.csv', index=False)

# Check 3: Delhi with a two-day vs one-day rule
check3 = pd.DataFrame([
    {'rule': 'Two days above 45.27', **back_test(dfs['Delhi'], 45.27, DANGER)},
    {'rule': 'One day at or above 45.27', **back_test(dfs['Delhi'], 45.27, DANGER, days=1, at_or_above=True)},
])
print("\nCheck 3: Delhi rule")
print(check3)
check3.to_csv('check3_delhi_one_day.csv', index=False)

# Check 4: percentile method ('mean' vs 'weak') for Surendranagar
check4 = []
for kind in ['mean', 'weak']:
    pct = percentileofscore(summer_tmax(dfs['Anand']), 43, kind=kind)
    th = float(np.percentile(summer_tmax(dfs['Surendranagar']), pct))
    res = analyse_city('Surendranagar', dfs['Surendranagar'].copy(), th)
    check4.append({'kind': kind, 'percentile': round(float(pct), 2), 'threshold': round(th, 2), **res})
check4 = pd.DataFrame(check4)
print("\nCheck 4: percentile method")
print(check4[['kind', 'percentile', 'threshold', 'miss_rate', 'paid_days', 'summers_paid',
              'wb_trigger', 'wb_paid_days', 'temp_worst_paid', 'wb_worst_paid']])
check4.to_csv('check4_percentile_kind.csv', index=False)

# Check 5: de-trended percentile thresholds
def detrended_summer_tmax(df):
    """April-June tmax with the linear trend removed, shifted to the 2025 level."""
    summer = df[(df['month'] >= 4) & (df['month'] <= 6)].copy()
    yearly_mean = summer.groupby('year')['tmax'].mean()
    fit = linregress(yearly_mean.index, yearly_mean.values)
    return summer['tmax'] - fit.slope * (summer['year'] - 2025)

ahm_pct_dt = percentileofscore(detrended_summer_tmax(dfs['Ahmedabad']), 43.72, kind='mean')
anand_pct_dt = percentileofscore(detrended_summer_tmax(dfs['Anand']), 43, kind='mean')
print(f"\nDe-trended Ahmedabad 43.72°C percentile: {round(float(ahm_pct_dt), 2)}%")
print(f"De-trended Anand 43°C percentile: {round(float(anand_pct_dt), 2)}%")

check5 = []
for name, pct in [('Surat', ahm_pct_dt), ('Vadodara', ahm_pct_dt), ('Surendranagar', anand_pct_dt)]:
    th_dt = float(np.percentile(detrended_summer_tmax(dfs[name]), pct))
    for method, th in [('original', thresholds[name]), ('detrended', th_dt)]:
        check5.append({'city': name, 'method': method, 'threshold': round(th, 2),
                       **back_test(dfs[name], th, DANGER)})
check5 = pd.DataFrame(check5)
print("\nCheck 5: de-trending")
print(check5)
check5.to_csv('check5_detrending.csv', index=False)

# Check 6: is the humid danger present during working hours? (hourly data, April-June, all years)
check6 = []
june_2017 = []
for name, (lat, lon) in coords.items():
    h = pd.concat([load_hourly_summer(name, lat, lon, year) for year in range(1991, 2026)],
                  ignore_index=True)
    h['date'] = h['time'].dt.date
    h['hour'] = h['time'].dt.hour
    working = (h['hour'] >= WORK_START) & (h['hour'] <= WORK_END)

    days = h.groupby('date').agg(wb_max=('wb', 'max'))
    days['dangerous'] = days['wb_max'] >= DANGER
    # Hour of the day's highest wet-bulb (earliest hour if tied)
    days['peak_hour'] = h.loc[h.groupby('date')['wb'].idxmax(), ['date', 'hour']].set_index('date')['hour']
    # At least one working hour at or above the danger level
    days['danger_in_work_hours'] = (h['wb'] >= DANGER)[working].groupby(h.loc[working, 'date']).any()
    days['danger_in_work_hours'] = days['danger_in_work_hours'].fillna(False).astype(bool)

    danger_days = days[days['dangerous']]
    n = len(danger_days)
    daily_count = int(dfs[name].loc[(dfs[name]['month'] >= 4) & (dfs[name]['month'] <= 6), 'dangerous'].sum())
    peak_in_work = danger_days['peak_hour'].between(WORK_START, WORK_END)
    check6.append({
        'city': name,
        'danger_days_hourly': n,
        'danger_days_daily': daily_count,     # should match danger_days_hourly
        'pct_peak_in_work_hours': round(peak_in_work.mean() * 100, 1) if n > 0 else None,
        'pct_danger_in_work_hours': round(danger_days['danger_in_work_hours'].mean() * 100, 1) if n > 0 else None,
    })

    # 1-7 June 2017 detail for Ahmedabad and Surat (to compare with the hand-made tables)
    if name in ['Ahmedabad', 'Surat']:
        week = h[(h['time'] >= '2017-06-01') & (h['time'] < '2017-06-08')]
        for day, g in week.groupby('date'):
            june_2017.append({
                'city': name,
                'date': day,
                'max_temp': g['t'].max(),
                'hours_of_max_temp': ', '.join(g.loc[g['t'] == g['t'].max(), 'time'].dt.strftime('%H:%M')),
                'max_wb': g['wb'].max(),
                'hours_of_max_wb': ', '.join(g.loc[g['wb'] == g['wb'].max(), 'time'].dt.strftime('%H:%M')),
            })

check6 = pd.DataFrame(check6)
print("\nCheck 6: humid danger during working hours (09:00-18:00)")
print(check6)
check6.to_csv('check6_working_hours.csv', index=False)

june_2017 = pd.DataFrame(june_2017)
print("\nCheck 6 detail: 1-7 June 2017")
print(june_2017)
june_2017.to_csv('check6_june_2017.csv', index=False)

# Every threshold used, and where it sits among that city's own April-June temperatures
estimated_from = {'Surat': 'Ahmedabad', 'Vadodara': 'Ahmedabad', 'Surendranagar': 'Anand'}
threshold_table = pd.DataFrame([
    {
        'city': name,
        'threshold': round(float(th), 2),
        'type': 'estimated' if name in estimated_from else 'published',
        'estimated_from': estimated_from.get(name, ''),
        'percentile_in_own_city': round(float(percentileofscore(summer_tmax(dfs[name]), th, kind='mean')), 2),
    }
    for name, th in thresholds.items()
])
print("\nThresholds used")
print(threshold_table)
threshold_table.to_csv('thresholds.csv', index=False)

# Validation: Mahila Housing Trust paid in Ahmedabad in 2024 but not in 2025
ahm = dfs['Ahmedabad'].copy()
hot = ahm['tmax'] > thresholds['Ahmedabad']
ahm['pays'] = hot & hot.shift(1, fill_value=False)

validation = []
for year, real_life in [(2024, 'paid'), (2025, 'not paid')]:
    summer = ahm[(ahm['year'] == year) & (ahm['month'] >= 4) & (ahm['month'] <= 6)]
    paid_dates = summer.loc[summer['pays'], 'date'].dt.strftime('%Y-%m-%d')
    validation.append({
        'year': year,
        'highest_max_temp': summer['tmax'].max(),
        'payout_days': len(paid_dates),
        'payout_dates': ', '.join(paid_dates),
        'real_life': real_life,
    })
validation = pd.DataFrame(validation)
print("\nValidation: Ahmedabad, 43.72°C for two consecutive days")
print(validation)
validation.to_csv('validation_ahmedabad.csv', index=False)