import pandas as pd
import os
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import random
import csv
import numpy as np
import matplotlib.colors as mcolors
from matplotlib.cm import get_cmap

# .%%%%%%%%%%%%%%%%%%% Separate LCOE %%%%%%%%%%%%%%%%%%%%
file = "Separate LCOE.csv"
z_levels=10                                         # %%%%%

df = pd.read_csv(file)
cols = df.columns

# Pull out unique values and sort them
x = np.sort(df[cols[0]].unique())
y = np.sort(df[cols[1]].unique())
z = np.zeros((len(y), len(x)))

# Assign the Z values. This is needed due to the format of the contour
for x_i, x_val in enumerate(x):
    for y_i, y_val in enumerate(y):
        z[y_i, x_i] = df.loc[
            (df[cols[0]] == x_val) & (df[cols[1]] == y_val), cols[2]
        ].iat[0]

fig, ax = plt.subplots(1, 1, dpi=150)
#cs = ax.contourf(x, y, z, cmap=pastel_cmap, levels=z_levels)

Colors = ['#0079C2', '#EEFF40', '#207020']  # Turquoise, Yellow, Green
# Colors = ['#0064FF', '#FFFF00', '#008000']  # blue, yellow, green
CustomCmap = LinearSegmentedColormap.from_list('turquoise_yellow_green', Colors)


cs = ax.contourf(x, y, z, cmap=CustomCmap, levels=z_levels)
ax.contour(x, y, z, levels= z_levels, colors = 'black',linestyles='solid', linewidths=0.1) # contours MP
ax.set_ylabel((cols[1].replace("?", "₂")))
ax.set_xlabel(cols[0])
cbar = fig.colorbar(cs, ax=ax)
cbar.set_label(cols[2], fontsize=12)

# Highlights levels
highlight_levels = [0, 0.25]                   # %%%%%%%%%%
#highlight_levels = [0] 

highlight = ax.contour(x, y, z, levels=highlight_levels, colors = ['black', 'blue'], linestyles=['dashed', 'dashed'], linewidths = [1])
highlight_labels = [f"LCOE = {z}" for z in highlight_levels]
handles, labels = highlight.legend_elements()

if highlight_levels:
    ax.legend(handles, highlight_labels, loc='upper right')

plt.title('Separate stacks LCOE')

plt.savefig("a fig " + file + ".png")
plt.close()

# .%%%%%%%%%%%%%%%%%%% Reversible LCOE %%%%%%%%%%%%%%%%%%%%
file = "Reversible LCOE.csv"
z_levels=40                                         # %%%%%

df = pd.read_csv(file)
cols = df.columns

# Pull out unique values and sort them
x = np.sort(df[cols[0]].unique())
y = np.sort(df[cols[1]].unique())
z = np.zeros((len(y), len(x)))

# Assign the Z values. This is needed due to the format of the contour
for x_i, x_val in enumerate(x):
    for y_i, y_val in enumerate(y):
        z[y_i, x_i] = df.loc[
            (df[cols[0]] == x_val) & (df[cols[1]] == y_val), cols[2]
        ].iat[0]

fig, ax = plt.subplots(1, 1, dpi=150)
#cs = ax.contourf(x, y, z, cmap=pastel_cmap, levels=z_levels)

Colors = ['#0079C2', '#EEFF40', '#207020']  # Turquoise, Yellow, Green
# Colors = ['#0064FF', '#FFFF00', '#008000']  # blue, yellow, green
CustomCmap = LinearSegmentedColormap.from_list('turquoise_yellow_green', Colors)


cs = ax.contourf(x, y, z, cmap=CustomCmap, levels=z_levels)
ax.contour(x, y, z, levels= z_levels, colors = 'black',linestyles='solid', linewidths=0.1) # contours MP
ax.set_ylabel((cols[1].replace("?", "₂")))
ax.set_xlabel(cols[0])
cbar = fig.colorbar(cs, ax=ax)
cbar.set_label(cols[2], fontsize=12)

# Highlights levels
highlight_levels = [0, 0.33]                   # %%%%%%%%%%
#highlight_levels = [0] 

highlight = ax.contour(x, y, z, levels=highlight_levels, colors = ['black', 'blue'], linestyles=['dashed', 'dashed'], linewidths = [1])
highlight_labels = [f"LCOE = {z}" for z in highlight_levels]
handles, labels = highlight.legend_elements()

if highlight_levels:
    ax.legend(handles, highlight_labels, loc='upper right')
plt.title('Reversible stacks LCOE')
plt.savefig("a fig " + file + ".png")
plt.close()



# .%%%%%%%%%%%%%%%%%%% Reversible - Separate LCOE %%%%%%%%%%%%%%%%%%%%
file = "Separate-Reversible LCOE.csv"
z_levels=10                                         # %%%%%

df = pd.read_csv(file)
cols = df.columns

# Pull out unique values and sort them
x = np.sort(df[cols[0]].unique())
y = np.sort(df[cols[1]].unique())
z = np.zeros((len(y), len(x)))

# Assign the Z values. This is needed due to the format of the contour
for x_i, x_val in enumerate(x):
    for y_i, y_val in enumerate(y):
        z[y_i, x_i] = df.loc[
            (df[cols[0]] == x_val) & (df[cols[1]] == y_val), cols[2]
        ].iat[0]

fig, ax = plt.subplots(1, 1, dpi=150)
#cs = ax.contourf(x, y, z, cmap=pastel_cmap, levels=z_levels)

Colors = ['#0079C2', '#EEFF40', '#207020']  # Turquoise, Yellow, Green
# Colors = ['#0064FF', '#FFFF00', '#008000']  # blue, yellow, green
CustomCmap = LinearSegmentedColormap.from_list('turquoise_yellow_green', Colors)


cs = ax.contourf(x, y, z, cmap=CustomCmap, levels=z_levels)
ax.contour(x, y, z, levels= z_levels, colors = 'black',linestyles='solid', linewidths=0.1) # contours MP
ax.set_ylabel((cols[1].replace("?", "₂")))
ax.set_xlabel(cols[0])
cbar = fig.colorbar(cs, ax=ax)
cbar.set_label(cols[2], fontsize=12)

# Highlights levels
#highlight_levels = [0, 0.25]                   # %%%%%%%%%%
highlight_levels = [0] 

highlight = ax.contour(x, y, z, levels=highlight_levels, colors = ['black', 'blue'], linestyles=['dashed', 'dashed'], linewidths = [1])
highlight_labels = [f"Difference in LCOE = {z}" for z in highlight_levels]
handles, labels = highlight.legend_elements()

if highlight_levels:
    ax.legend(handles, highlight_labels, loc='upper right')
plt.title('Difference in LCOE (reversible-separate)')
plt.savefig("a fig " + file + ".png")
plt.close()


# .%%%%%%%%%%%%%%%%%%% Reversible - Tech Improvements LCOE %%%%%%%%%%%%%%%%%%%%
file = "Reversible tech improvements LCOE.csv"
z_levels=10                                         # %%%%%

df = pd.read_csv(file)
cols = df.columns

# Pull out unique values and sort them
x = np.sort(df[cols[0]].unique())
y = np.sort(df[cols[1]].unique())
z = np.zeros((len(y), len(x)))

# Assign the Z values. This is needed due to the format of the contour
for x_i, x_val in enumerate(x):
    for y_i, y_val in enumerate(y):
        z[y_i, x_i] = df.loc[
            (df[cols[0]] == x_val) & (df[cols[1]] == y_val), cols[2]
        ].iat[0]

fig, ax = plt.subplots(1, 1, dpi=150)
#cs = ax.contourf(x, y, z, cmap=pastel_cmap, levels=z_levels)

Colors = ['#0079C2', '#EEFF40', '#207020']  # Turquoise, Yellow, Green
# Colors = ['#0064FF', '#FFFF00', '#008000']  # blue, yellow, green
CustomCmap = LinearSegmentedColormap.from_list('turquoise_yellow_green', Colors)


cs = ax.contourf(x, y, z, cmap=CustomCmap, levels=z_levels)
ax.contour(x, y, z, levels= z_levels, colors = 'black',linestyles='solid', linewidths=0.1) # contours MP
ax.set_ylabel('Unitized stack cost ($/m²)')
ax.set_xlabel('$V_{\mathrm{FC}}/V_{\mathrm{EC}}$')
cbar = fig.colorbar(cs, ax=ax)
cbar.set_label(cols[2], fontsize=12)

# Highlights levels
highlight_levels = [.34, .59, 0.64]                   # %%%%%%%%%%
#highlight_levels = [0] 

highlight = ax.contour(x, y, z, levels=highlight_levels, colors = [ 'black', 'blue', 'black'], linestyles=[ 'dashed', 'dashed', 'solid'], linewidths = [1, 1, 1])
#highlight = ax.contour(x, y, z, levels=highlight_levels, colors = ['black', 'blue'], linestyles=['dashed', 'dashed'], linewidths = [1])
#highlight_labels = [f"LCOE = {z}" for z in highlight_levels]
highlight_labels = ["Industrial CT @10%CF = 0.34", "Aeroderivative CT @10%CF = 0.59", "Industrial CT @5%CF = 0.64"]
#highlight_labels = []
handles, labels = highlight.legend_elements()

plt.scatter(0.36, 23404, color='black', marker='o', label='Dot 1')  # Circle
plt.scatter(0.44, 7391, color='black', marker='s', label='Dot 2')  # Square
plt.scatter(0.44, 3285, color='black', marker='^', label='Dot 3')  # Triangle


if highlight_levels:
    ax.legend(handles, highlight_labels, loc='upper right')

plt.title('Reversible stacks tech improvements')
plt.savefig("a fig " + file + ".png")
plt.close()



# .%%%%%%%%%%%%%%%%%%% Separate - Tech Improvements LCOE %%%%%%%%%%%%%%%%%%%%
file = "Separate tech improvements LCOE.csv"
z_levels=10                                         # %%%%%

df = pd.read_csv(file)
cols = df.columns

# Pull out unique values and sort them
x = np.sort(df[cols[0]].unique())
y = np.sort(df[cols[1]].unique())
z = np.zeros((len(y), len(x)))

# Assign the Z values. This is needed due to the format of the contour
for x_i, x_val in enumerate(x):
    for y_i, y_val in enumerate(y):
        z[y_i, x_i] = df.loc[
            (df[cols[0]] == x_val) & (df[cols[1]] == y_val), cols[2]
        ].iat[0]

fig, ax = plt.subplots(1, 1, dpi=150)
#cs = ax.contourf(x, y, z, cmap=pastel_cmap, levels=z_levels)

Colors = ['#0079C2', '#EEFF40', '#207020']  # Turquoise, Yellow, Green
# Colors = ['#0064FF', '#FFFF00', '#008000']  # blue, yellow, green
CustomCmap = LinearSegmentedColormap.from_list('turquoise_yellow_green', Colors)


cs = ax.contourf(x, y, z, cmap=CustomCmap, levels=z_levels)
ax.contour(x, y, z, levels= z_levels, colors = 'black',linestyles='solid', linewidths=0.1) # contours MP
ax.set_ylabel('Discrete EL stack cost ($/m²)')
ax.set_xlabel('$V_{\mathrm{FC}}/V_{\mathrm{EC}}$')
cbar = fig.colorbar(cs, ax=ax)
cbar.set_label(cols[2], fontsize=12)

# Highlights levels
highlight_levels = [.34, .59, 0.64]                   # %%%%%%%%%%
#highlight_levels = [0] 

highlight = ax.contour(x, y, z, levels=highlight_levels, colors = [ 'black', 'blue', 'black'], linestyles=[ 'dashed', 'dashed', 'solid'], linewidths = [1, 1, 1])
#highlight = ax.contour(x, y, z, levels=highlight_levels, colors = ['black', 'blue'], linestyles=['dashed', 'dashed'], linewidths = [1])
#highlight_labels = [f"LCOE = {z}" for z in highlight_levels]
highlight_labels = ["Industrial CT @10%CF = 0.34", "Aeroderivative CT @10%CF = 0.59", "Industrial CT @5%CF = 0.64"]
#highlight_labels = []
handles, labels = highlight.legend_elements()

plt.scatter(0.36, 23404, color='black', marker='o', label='Dot 1')  # Circle
plt.scatter(0.44, 7391, color='black', marker='s', label='Dot 2')  # Square
plt.scatter(0.44, 3285, color='black', marker='^', label='Dot 3')  # Triangle


if highlight_levels:
    ax.legend(handles, highlight_labels, loc='upper right')
plt.title("Separate stacks tech improvements")
plt.savefig("a fig " + file + ".png")
plt.close()

