def calculate_equipment_cost_per_kW(equipment_ratings, df_equipment_costs, project_size, equipment_string):
    unit_rating = equipment_ratings.loc[
        equipment_ratings['Equipment'] == equipment_string, 'Unit rating (kW/unit)'
    ].values[0]
    
    num_units = equipment_ratings.loc[
        equipment_ratings['Equipment'] == equipment_string, 'Number of units'
    ].values[0]
    
    cost_per_kw = df_equipment_costs.loc[
        equipment_string, 'Cost ($/kWnet)'
    ]
    
    total_cost = cost_per_kw * unit_rating * num_units
    equipment_cost_per_kW = total_cost / project_size
    
    return equipment_cost_per_kW



