def get_equipment_cost(equipment_ratings,df_equipment_costs,project_size,equipment_string):
    
    equipment_cost_per_kW = df_equipment_costs.loc[equipment_string,'Cost ($/kWnet)']*equipment_ratings.loc[equipment_ratings['Equipment']==equipment_string,'Unit rating (kW/unit)'].values.tolist()[0]*equipment_ratings.loc[equipment_ratings['Equipment']==equipment_string,'Number of units'].values.tolist()[0]/project_size
    
    return equipment_cost_per_kW



