"""Build the 'how does Dallas compare' files from the MAP archive. Run: python -m src.context
Reads data/map_ucr.csv (python -m src.get_data first). Writes two small files into reports/."""
import pandas as pd                                   # the DataFrame library

df = pd.read_csv("data/map_ucr.csv")                  # every US agency, 1965-2025: ORI, Name, YEAR, MRD (murders), CLR (cleared)

# --- 1. the national rate, year by year: all agencies added together ---
nat = df.groupby("YEAR").agg(reported=("MRD", "sum"), cleared=("CLR", "sum"))   # one row per year
nat["clearance"] = nat["cleared"] / nat["reported"]   # same definition as Dallas's own series
nat.index.name = "year"                               # lowercase, to match dallas_series.csv
nat.to_csv("reports/national_series.csv")

# --- 2. the 15 departments with the most murders in the last full decade ---
recent = df[df["YEAR"].between(2015, 2024)]           # ten full years; 2025 is still partial
peers = (recent.groupby(["ORI", "Name"])              # one row per department
               .agg(murders=("MRD", "sum"), cleared=("CLR", "sum"))
               .reset_index()
               .sort_values("murders", ascending=False)
               .head(15))                             # the 15 with the most murders
peers["clearance"] = peers["cleared"] / peers["murders"]
peers["city"] = peers["Name"].str.title()             # MAP stores names in capitals
peers.loc[peers["ORI"] == "DCMPD00", "city"] = "Washington, DC"     # MAP calls it just "WASHINGTON"
peers[["city", "ORI", "murders", "cleared", "clearance"]].to_csv("reports/peer_cities.csv", index=False)
print(peers[["city", "murders", "clearance"]].round(3).to_string(index=False))
