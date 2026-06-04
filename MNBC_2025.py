import sys, argparse, datetime
import matplotlib.pyplot as plt
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("--town", required=True)
parser.add_argument("--site-class", default="D", choices=["A", "B", "C", "D", "E"], help="Site Class (Default: D)")
parser.add_argument("--occupancy-category", required=True, choices=["I", "II", "III", "IV"])
parser.add_argument("--height", required=True, type=float)
parser.add_argument("--weight", type=float)
args = parser.parse_args()

def format_city_name(city):
    title_case = city.title()
    snake_case = city.lower().replace(" ", "_")
    return title_case, snake_case
city_input = args.town
title, snake = format_city_name(city_input)

# CSV Lookup, Wind
found_wind = False
try:
    with open("Wind.csv", "r", encoding="utf-8") as f:
        lines = f.readlines()
        for line in lines[1:]:
            parts = line.strip().split(",")
            if len(parts) < 4: continue

            city, lonw, latw, wind = parts

            if args.town.lower() == city.lower():
                found_wind = True
                print("\n" + "\033[1;7m" + " Wind Data " + "\033[0m")
                print(f"\nCity: {title}")
                print(f"Longitude: {float(lonw)}")
                print(f"Latitude: {float(latw)}")
                print(f"Wind Speed: {wind} mph")
                break
except FileNotFoundError:
    print("\n" + "Error: Wind.csv not found.")

if not found_wind:
    print(f"\nNo wind data found for the town: {title}")

# CSV Lookup, SS, and S1
found = False
try:
    with open("SS_S1.csv", "r", encoding="utf-8") as f:
        lines = f.readlines()
        for line in lines[1:]:
            parts = line.strip().split(",")
            if len(parts) < 6: continue

            state_division, town, lon, lat, SS, S1 = parts

            if args.town.lower() == town.lower():
                found = True
                break
except FileNotFoundError:
    print("\n" + "Error: SS_S1.csv not found.")
    sys.exit(1)

if not found:
    print(f"\nNo seismic data found for the town: {title}")
    sys.exit(1)
SS = float(SS)
S1 = float(S1)

print("\n" + "\033[1;7m" + " Seismic Data " + "\033[0m")
print(f"\nState or Division: {state_division}")
print(f"Town: {town}")
print(f"Lon: {float(lon)}    Lat: {float(lat)}")
print(f"Site Class (Default: D): {args.site_class}")

# Map Occupancy Category to Importance Factor

Ie_map = {
    "I": 1.0,
    "II": 1.0,
    "III": 1.25,
    "IV": 1.5,
}

Ie = Ie_map.get(args.occupancy_category)

print(f"Occupancy Category: {args.occupancy_category}")
print(f"Ie: {Ie}")

print(f"SS: {SS:.2f}      S1: {S1:.2f}")

# Site Coefficients
Fa_data = {
    "SS": [0.25, 0.5, 0.75, 1.0, 1.25],
    "A": [0.8, 0.8, 0.8, 0.8, 0.8],
    "B": [1.0, 1.0, 1.0, 1.0, 1.0],
    "C": [1.2, 1.2, 1.1, 1.0, 1.0],
    "D": [1.6, 1.4, 1.2, 1.1, 1.0],
    "E": [2.7, 1.7, 1.2, 0.9, 0.9],
}

Fv_data = {
    "S1": [0.1, 0.2, 0.3, 0.4, 0.5],
    "A": [0.8, 0.8, 0.8, 0.8, 0.8],
    "B": [1.0, 1.0, 1.0, 1.0, 1.0],
    "C": [1.7, 1.6, 1.5, 1.4, 1.3],
    "D": [2.4, 2.0, 1.8, 1.6, 1.5],
    "E": [3.5, 3.5, 2.8, 2.4, 2.4],
}

# Interpolation Function
def interp(x, xp, yp):
    if x <= xp[0]: return yp[0]
    if x >= xp[-1]: return yp[-1]
    i = next(idx for idx, val in enumerate(xp) if val >= x)
    return yp[i-1] + (x - xp[i-1]) * (yp[i] - yp[i-1]) / (xp[i] - xp[i-1])

Fa = interp(SS, Fa_data["SS"], Fa_data[args.site_class])
Fv = interp(S1, Fv_data["S1"], Fv_data[args.site_class])
SMS = Fa * SS
SM1 = Fv * S1
SDS = (2/3) * SMS
SD1 = (2/3) * SM1

print(f"Fa: {Fa:.3f}     Fv: {Fv:.3f}")
print(f"SMS: {SMS:.3f}    SM1: {SM1:.3f}")
print(f"SDS: {SDS:.3f}    SD1: {SD1:.3f}")

# Seismic Design Category
def get_SDC_and_level(SDS, SD1, occupancy_category, S1):
    # Map occupancy category to column index
    occ_idx = {"I": 0, "II": 1, "III": 2, "IV": 3}.get(occupancy_category, 0)
    lvl_SDS = next((i for i, val in enumerate([0.167, 0.33, 0.5, 0.9]) if SDS < val), 4)
    lvl_SD1 = next((i for i, val in enumerate([0.067, 0.133, 0.2, 0.5]) if SD1 < val), 4)
    lvl = 5 if S1 >= 0.75 else max(lvl_SDS, lvl_SD1)

    levels = ["Very Low", "Low", "Moderate", "High", "Severe", "Extreme"]

    SDC_matrix = [
        ["A", "A", "A", "B"], # 0: Very Low
        ["A", "A", "B", "C"], # 1: Low
        ["A", "B", "C", "D"], # 2: Moderate
        ["B", "C", "D", "D"], # 3: High
        ["C", "D", "D", "D"], # 4: Severe
        ["D", "D", "E", "F"], # 5: Extreme
    ]
    return SDC_matrix[lvl][occ_idx], levels[lvl]

SDC, level_of_seismicity = get_SDC_and_level(SDS, SD1, args.occupancy_category, S1)

print(f"SDC: {SDC} ({level_of_seismicity})")

# Dictionary mapping SDC to permitted 'Not Limited' frames
sdc_mapping = {
    "A": ["OMRF", "IMRF", "SMRF"],
    "B": ["OMRF", "IMRF", "SMRF"],
    "C": ["IMRF", "SMRF"],
    "D": ["SMRF"],
    "E": ["SMRF"],
    "F": ["SMRF"]
}
permitted_frames = sdc_mapping.get(SDC.upper(), [])
frame_string = ", ".join(permitted_frames)
print(f"Permitted Frame(s): {frame_string}")

# Period Calculation
print(f"Building Height: {args.height} ft")
TL = 6
Ta = 0.016 * (args.height ** 0.9)
print(f"Ta: {Ta:.3f} s")
print(f"TL: {TL} s")

# Loop until valid input is received
if frame_string == "SMRF":
  frame = "SMRF"
else:
  while True:
    frame_input = input(f"\nFrame to Use (Options: {frame_string}) [Default: SMRF]: ").strip().upper()

    # Handle default value
    if frame_input == "":
        frame = "SMRF"
    else:
        frame = frame_input

    # Validate against permitted_frames
    if frame in permitted_frames:
        break
    else:
        print(f"\nInvalid frame. Please choose from: {frame_string}")

R_map = {"OMRF": 3.0, "IMRF": 5.0, "SMRF": 8.0}
R = R_map.get(frame)
print(f"\nFrame Used: {frame}   R: {R}")

# Seismic Response Coefficient
Cs_calc = SDS / (R / Ie)

if Ta <= TL:
   Cs_max = SD1 / (Ta * (R / Ie))
else:
   Cs_max = (SD1 * TL) / ((Ta ** 2) * (R / Ie))

Cs_min = max(0.044 * SDS * Ie, 0.01)

if S1 >= 0.6:
   Cs_min = max(Cs_min, (0.5 * S1) / (R / Ie))

Cs = max(min(Cs_calc, Cs_max), Cs_min)
print(f"Cs: [Calculated: {Cs_calc:.3f}, Max: {Cs_max:.3f}, Min: {Cs_min:.3f}]")
print(f"Governing Cs: {Cs:.3f}")

if args.weight:
# 6. Final Base Shear
   V = Cs * args.weight
   print(f"Effective Seismic Weight: {args.weight:.3f}")
   print(f"Seismic Base Shear: {V:.3f} units of weight")
else:
   print(f"\nEffective seismic weight (--weight) is not defined. Base shear is not calculated.")

# Font and LaTeX settings
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
})

site_colors = {"A": "blue", "B": "green", "C": "orange", "D": "red", "E": "purple"}

periods = np.linspace(0, 8, 500)
fig, ax = plt.subplots(figsize=(7, 5))

# Figure
for sc in ["A", "B", "C", "D", "E"]:
    sc_Fa = interp(SS, Fa_data["SS"], Fa_data[sc])
    sc_Fv = interp(S1, Fv_data["S1"], Fv_data[sc])
    sc_SDS = (2/3) * (sc_Fa * SS)
    sc_SD1 = (2/3) * (sc_Fv * S1)
    
    sc_Ts = sc_SD1 / sc_SDS
    sc_T0 = 0.2 * sc_Ts
    
    Sa_values = [
        sc_SDS * (0.4 + 0.6 * T / sc_T0) if T < sc_T0 else
        sc_SDS if T <= sc_Ts else
        sc_SD1 / T if T <= TL else
        (sc_SD1 * TL) / (T**2)
        for T in periods
    ]
    ax.plot(periods, Sa_values, linewidth=1.5, color=site_colors[sc], label=f'Site Class {sc}')

drsc = f"Design Response Spectrum Curve for {title} (MNBC 2025)"

# Label
ax.set_title(drsc, fontsize=14, fontweight='bold', pad=20)
ax.set_xlabel(r'Period, $\mathrm{T}$ (sec)', fontsize=12, labelpad=14)
ax.set_ylabel(r'Design Spectral Acceleration, $\mathrm{S_a}$ (g)', fontsize=12, labelpad=12)

# TL line
ax.axvline(x=TL, color='gray', linestyle='--', linewidth=1, alpha=0.7)
ax.text(TL, -0.1, r'$\mathrm{T_L}$', color='blue', ha='center', transform=ax.get_xaxis_transform(), fontsize=11)

# Decoration
ax.grid(True, which='both', linestyle=':', alpha=0.6)
ax.set_xlim(0, 8)
ax.set_xticks(np.arange(0, 9, 1))
ax.set_ylim(bottom=0) # Y-axis starts from 0
ax.legend(loc='upper right')

# Layout and Saving
date_str = datetime.datetime.now().strftime("%Y%m%d")
filename = f"rs_curve_{snake}_{date_str}.png"
plt.tight_layout()
plt.savefig(filename, dpi=300, bbox_inches='tight')

print(f"\nDesign response spectrum curve saved as {filename}.")
