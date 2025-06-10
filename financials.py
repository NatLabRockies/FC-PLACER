def calculate_labor_inflation(year, labor_data_year, df_cpi):
    labor_inflation = df_cpi.loc[year, 'cpi']/df_cpi.loc[labor_data_year, 'cpi']
    return labor_inflation

def calculate_hist_cost_index(year, df_hist_cost):
    hist_cost_index = df_hist_cost.loc[year,'cost_index']/df_hist_cost.loc[2020,'cost_index']
    return hist_cost_index


def calculate_inflation(df_cpi, year):
    df_c = df_cpi
    df_c['Change'] = df_c['cpi'] / df_c.loc[2022, 'cpi']
    inflation = df_c.loc[year, 'Change']
    print("Inflation", inflation)
    return inflation