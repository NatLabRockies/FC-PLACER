# Evan Reznicek
# October 14, 2025
# Stationary PEMFC fuel cell LCOE analysis

import os
import sys
import pandas as pd
import numpy as np
import ProFAST

def run_profast(plant_capacity_kWhpday,analysis_start,plant_life,install_years,gen_inflation,
                land_cost_USD,capacity_factor,property_tax_insurance,total_overnight_cost_noland_USD,
                fixed_om_USDpyr,plant_type,fuel_usage,fuel_price,var_om_USDpkWh,stack_replacement_schedule):

    pf = ProFAST.ProFAST('blank')

    pf.set_params('commodity',{"name":'Hydrogen',"unit":"kg","initial price":100,"escalation":gen_inflation})
    pf.set_params('capacity',plant_capacity_kWhpday) #units/day
    pf.set_params('maintenance',{"value":0,"escalation":gen_inflation})
    pf.set_params('analysis start year',analysis_start)
    pf.set_params('operating life',plant_life)
    pf.set_params('installation months',install_years*12)
    pf.set_params('installation cost',{"value":0,"depr type":"Straight line","depr period":4,"depreciable":False})
    pf.set_params('non depr assets',land_cost_USD)
    pf.set_params('end of proj sale non depr assets',land_cost_USD*(1+gen_inflation)**plant_life)
    pf.set_params('demand rampup',0)
    # pf.set_params('long term utilization',elec_cf)
    pf.set_params('long term utilization',capacity_factor) #09/05
    pf.set_params('credit card fees',0)
    pf.set_params('sales tax',0)
    pf.set_params('license and permit',{'value':00,'escalation':gen_inflation})
    pf.set_params('rent',{'value':0,'escalation':gen_inflation})
    pf.set_params('property tax and insurance',property_tax_insurance)
    pf.set_params('admin expense',0)
    pf.set_params('total income tax rate',0.257)
    pf.set_params('capital gains tax rate',0.15)
    pf.set_params('sell undepreciated cap',True)
    pf.set_params('tax losses monetized',True)
    pf.set_params('general inflation rate',gen_inflation)
    pf.set_params('leverage after tax nominal discount rate',0.102)
    pf.set_params('debt equity ratio of initial financing',0.62)
    pf.set_params('debt type','Revolving debt')
    pf.set_params('debt interest rate',0.044)
    pf.set_params('cash onhand',3)

    if plant_type == 'Fuel cell':
        pf.add_capital_item(name="Capital cost",cost=total_overnight_cost_noland_USD,depr_type="MACRS",depr_period=7,refurb=list(stack_replacement_schedule))
    else:
        pf.add_capital_item(name="Capital cost",cost=total_overnight_cost_noland_USD,depr_type="MACRS",depr_period=7,refurb=[0])

    pf.add_fixed_cost(name="Fixed O&M Cost",usage=1.0,unit='$/year',cost=fixed_om_USDpyr,escalation=gen_inflation)



    if plant_type == 'Fuel cell':
        pf.add_feedstock(name='Hydrogen',usage=fuel_usage,unit='kg-H2',cost=fuel_price,escalation=gen_inflation)
    else:
        pf.add_feedstock(name = 'Natural gas',usage = fuel_usage,unit = 'MMBTU',cost= fuel_price,escalation=gen_inflation)
    pf.add_feedstock(name='Var O&M',usage=1.0,unit='$/kg',cost=var_om_USDpkWh,escalation=gen_inflation)

    sol = pf.solve_price()

    summary = pf.summary_vals

    price_breakdown = pf.get_cost_breakdown()

    return sol['price']