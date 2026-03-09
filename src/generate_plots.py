import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import warnings

warnings.filterwarnings("ignore")

# 1. Load the Data
CSV_FILE = "../data/factorial_summary_results.csv"
try:
    df = pd.read_csv(CSV_FILE)
except FileNotFoundError:
    print(f"Error: Could not find {CSV_FILE}.")
    exit()

sns.set_theme(style="whitegrid", context="paper", font_scale=1.2)
arch_palette = {"Fixed": "#7f8c8d", "Cloud": "#3498db", "Edge": "#2ecc71"}
network_palette = {"Cloud": "#3498db", "Edge": "#2ecc71"}
density_order = ["Low", "Medium", "High"]

print("Generating 9 Plots.")

# ==========================================
# Plot 1: Average Vehicle Waiting Time
# ==========================================
plt.figure(figsize=(7, 5))
sns.barplot(data=df, x="Density", y="Avg_Wait_Time_s", hue="Architecture",
            palette=arch_palette, order=density_order, capsize=0.1, err_kws={'linewidth': 1.5})
plt.title("Average Vehicle Waiting Time across Traffic Densities", fontweight="bold")
plt.ylabel("Wait Time (Seconds)")
plt.xlabel("Traffic Density")
plt.legend(title="Architecture")
plt.tight_layout()
plt.savefig("../plots/plot_1_waiting_time.pdf")
plt.close()

# ==========================================
# Plot 2: Emergency Vehicle Clearance Time
# ==========================================
plt.figure(figsize=(7, 5))
sns.barplot(data=df, x="Density", y="Ambulance_Clearance_s", hue="Architecture",
            palette=arch_palette, order=density_order, capsize=0.1, err_kws={'linewidth': 1.5})
plt.title("Ambulance Intersection Clearance Time", fontweight="bold")
plt.ylabel("Clearance Time (Seconds)")
plt.xlabel("Traffic Density")
plt.legend(title="Architecture")
plt.tight_layout()
plt.savefig("../plots/plot_2_ambulance_clearance.pdf")
plt.close()

# ==========================================
# Plot 3: Average Queue Length
# ==========================================
plt.figure(figsize=(7, 5))
sns.barplot(data=df, x="Density", y="Avg_Queue_Length", hue="Architecture",
            palette=arch_palette, order=density_order, capsize=0.1, err_kws={'linewidth': 1.5})
plt.title("Average Queue Length Impact", fontweight="bold")
plt.ylabel("Queue Length (Vehicles)")
plt.xlabel("Traffic Density")
plt.legend(title="Architecture")
plt.tight_layout()
plt.savefig("../plots/plot_3_queue_length.pdf")
plt.close()

# ==========================================
# Plot 4: CO2 Emissions
# ==========================================
df["Total_CO2_g"] = df["Total_CO2_mg"] / 1000.0 # Convert to grams
plt.figure(figsize=(7, 5))
sns.barplot(data=df, x="Density", y="Total_CO2_g", hue="Architecture",
            palette=arch_palette, order=density_order, capsize=0.1, err_kws={'linewidth': 1.5})
plt.title("Total CO2 Emissions per Scenario", fontweight="bold")
plt.ylabel("CO2 Emissions (Grams)")
plt.xlabel("Traffic Density")
plt.legend(title="Architecture")
plt.tight_layout()
plt.savefig("../plots/plot_4_co2_emissions.pdf")
plt.close()

# ==========================================
# Plot 5: Network Energy Efficiency
# ==========================================
df_network = df[df["Architecture"].isin(["Cloud", "Edge"])].copy()
plt.figure(figsize=(7, 5))
sns.barplot(data=df_network, x="Density", y="Total_Energy_J", hue="Architecture",
            palette=network_palette, order=density_order, capsize=0.1, err_kws={'linewidth': 1.5})
plt.title("Architectural Energy Consumption (Data Transmission)", fontweight="bold")
plt.ylabel("Energy Consumed (Joules)")
plt.xlabel("Traffic Density")
plt.legend(title="Architecture")
plt.tight_layout()
plt.savefig("../plots/plot_5_network_energy.pdf")
plt.close()

# ==========================================
# Plot 6: Average System Latency
# ==========================================
plt.figure(figsize=(7, 5))
sns.barplot(data=df_network, x="Density", y="Avg_Latency_s", hue="Architecture",
            palette=network_palette, order=density_order, capsize=0.1, err_kws={'linewidth': 1.5})
plt.title("Average Network/Processing Latency per Action", fontweight="bold")
plt.ylabel("Latency (Seconds)")
plt.xlabel("Traffic Density")
plt.legend(title="Architecture")
plt.tight_layout()
plt.savefig("../plots/plot_6_system_latency.pdf")
plt.close()

# ==========================================
# Plot 7: NOx Emissions
# ==========================================
df["Total_NOx_g"] = df["Total_NOx_mg"] / 1000.0 # Convert to grams
plt.figure(figsize=(7, 5))
sns.barplot(data=df, x="Density", y="Total_NOx_g", hue="Architecture",
            palette=arch_palette, order=density_order, capsize=0.1, err_kws={'linewidth': 1.5})
plt.title("Total NOx Air Pollution per Scenario", fontweight="bold")
plt.ylabel("NOx Emissions (Grams)")
plt.xlabel("Traffic Density")
plt.legend(title="Architecture")
plt.tight_layout()
plt.savefig("../plots/plot_7_nox_emissions.pdf")
plt.close()

# ==========================================
# Plot 8: Urban Fuel Consumption
# ==========================================
df["Total_Fuel_L"] = df["Total_Fuel_ml"] / 1000.0 # Convert to Liters
plt.figure(figsize=(7, 5))
sns.barplot(data=df, x="Density", y="Total_Fuel_L", hue="Architecture",
            palette=arch_palette, order=density_order, capsize=0.1, err_kws={'linewidth': 1.5})
plt.title("Total Fuel Consumption Impact", fontweight="bold")
plt.ylabel("Fuel Consumption (Liters)")
plt.xlabel("Traffic Density")
plt.legend(title="Architecture")
plt.tight_layout()
plt.savefig("../plots/plot_8_fuel_consumption.pdf")
plt.close()

# ==========================================
# Plot 9: Core Network Bandwidth Consumption
# ==========================================
# Convert KB to MB
df_network["Total_Bandwidth_MB"] = df_network["Total_Bandwidth_KB"] / 1024.0

plt.figure(figsize=(7, 5))
sns.barplot(data=df_network, x="Density", y="Total_Bandwidth_MB", hue="Architecture",
            palette=network_palette, order=density_order, capsize=0.1, err_kws={'linewidth': 1.5})
plt.title("Core Network Bandwidth Utilization", fontweight="bold")
plt.ylabel("Data Transmitted (Megabytes)")
plt.xlabel("Traffic Density")
plt.legend(title="Architecture")
plt.tight_layout()
plt.savefig("../plots/plot_9_network_bandwidth.pdf")
plt.close()

print("Successfully generated all 9 plots!")