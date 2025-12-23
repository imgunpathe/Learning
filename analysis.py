import pandas as pd
import numpy as np

# Load data
df = pd.read_csv("tyre_production_data.csv")
df["timestamp"] = pd.to_datetime(df["timestamp"])

# -------------------------------------------------
# BASIC COUNTS
# -------------------------------------------------

TOTAL_SLOTS = len(df)                # 144
EXPECTED_TYRES = TOTAL_SLOTS         # 1 tyre per 10 min

ACTUAL_TYRES = df["tyre_produced"].sum()

# -------------------------------------------------
# AVAILABILITY
# -------------------------------------------------

RUN_SLOTS = (df["machine_status"] == "RUN").sum()
AVAILABILITY = RUN_SLOTS / TOTAL_SLOTS

# -------------------------------------------------
# PERFORMANCE
# -------------------------------------------------

GOOD_RUN_SLOTS = df[
    (df["machine_status"] == "RUN") &
    (df["tyre_produced"] == 1)
].shape[0]

PERFORMANCE = GOOD_RUN_SLOTS / RUN_SLOTS if RUN_SLOTS > 0 else 0

# -------------------------------------------------
# QUALITY (NEW)
# -------------------------------------------------

# Assume 3% rejection rate (realistic for tyres)
df["good_tyre"] = 0

produced_idx = df[df["tyre_produced"] == 1].index
reject_count = int(0.03 * len(produced_idx))

reject_idx = np.random.choice(produced_idx, reject_count, replace=False)
df.loc[produced_idx, "good_tyre"] = 1
df.loc[reject_idx, "good_tyre"] = 0

QUALITY = df["good_tyre"].sum() / ACTUAL_TYRES if ACTUAL_TYRES > 0 else 0

# -------------------------------------------------
# FULL OEE
# -------------------------------------------------

OEE = AVAILABILITY * PERFORMANCE * QUALITY

# -------------------------------------------------
# ENERGY CALCULATION (NEW)
# -------------------------------------------------

# Base energy consumption per cycle (kWh)
df["energy_kwh"] = 0

for i, row in df.iterrows():
    if row["machine_status"] == "RUN":
        # Base energy for curing
        energy = np.random.normal(5, 0.5)
        # Extra energy if slow cycle
        if row["cycle_time_min"] > 10:
            energy += 0.8
        df.at[i, "energy_kwh"] = round(energy, 2)

TOTAL_ENERGY = df["energy_kwh"].sum()
ENERGY_PER_TYRE = TOTAL_ENERGY / df["good_tyre"].sum()

# -------------------------------------------------
# SHIFT ASSIGNMENT
# -------------------------------------------------

def assign_shift(hour):
    if 6 <= hour < 14:
        return "Shift A (06–14)"
    elif 14 <= hour < 22:
        return "Shift B (14–22)"
    else:
        return "Shift C (22–06)"

df["hour"] = df["timestamp"].dt.hour
df["shift"] = df["hour"].apply(assign_shift)

# -------------------------------------------------
# SHIFT-WISE SUMMARY
# -------------------------------------------------

shift_summary = (
    df.groupby("shift")
    .agg(
        expected_tyres=("tyre_produced", "count"),
        produced_tyres=("tyre_produced", "sum"),
        good_tyres=("good_tyre", "sum"),
        energy_kwh=("energy_kwh", "sum")
    )
    .reset_index()
)

shift_summary["energy_per_tyre"] = (
    shift_summary["energy_kwh"] /
    shift_summary["good_tyres"]
)

# -------------------------------------------------
# SAVE OUTPUTS
# -------------------------------------------------

kpi = pd.DataFrame({
    "metric": [
        "Availability (%)",
        "Performance (%)",
        "Quality (%)",
        "OEE (%)",
        "Energy per Tyre (kWh)"
    ],
    "value": [
        round(AVAILABILITY * 100, 2),
        round(PERFORMANCE * 100, 2),
        round(QUALITY * 100, 2),
        round(OEE * 100, 2),
        round(ENERGY_PER_TYRE, 2)
    ]
})

kpi.to_csv("summary_kpi.csv", index=False)
shift_summary.to_csv("shift_summary.csv", index=False)

print("Full OEE & energy analysis completed")
print(kpi)
