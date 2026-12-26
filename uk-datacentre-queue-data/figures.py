#!/usr/bin/env python3
"""Works out every computed figure of the paper on Britain's data centre grid queue from its inputs.

Usage: python3 figures.py
Reads figures.csv (each input with its source, place, date and the words of the source), stages_national_network.csv
(counted by read_stage_chart.py), holders.csv and monthly_peaks_national_demand.csv. Writes results.csv and compares each result
with the figure as the paper prints it. The last line says whether all agree; if not, the program ends with an error.
Needs Python 3 and nothing else. National network: transmission. Local networks: distribution. Great Britain, except the
two counts by Science Works and Savills, which cover the UK.
"""
import csv, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
rows = lambda name: list(csv.DictReader(open(HERE / name, encoding="utf-8")))
v = {r["id"]: float(r["value"]) for r in rows("figures.csv")}
stages = rows("stages_national_network.csv"); stage = {k: sum(int(r[k]) for r in stages) for k in stages[0] if k != "connection_year"}
peaks = rows("monthly_peaks_national_demand.csv"); holders = rows("holders.csv"); q = v["queue_gw"]
built = v["planning_mw"] / 1000; wide = v["announced_mw"] / 1000; market = (v["building_mw"] + v["committed_mw"]) / 1000; r = v["grid_ratio"]
commit = v["national_gw"] - v["stage_unknown_gw"] - v["stage_land_gw"]
WORDS = {"national_share": "about three quarters", "energy_share": "another third", "operator_share": "about a sixth", "cost_gdp": "almost a quarter", "answered": "not printed, base of the 48%", "commit_projects": "34 and 7", "counted_projects": "171", "added_2030": "3 to 4", "added_2030_from_2025": "3 to 4"}
RESULTS = [  # id, what, formula, value, rounded as in the paper, unit
 ("times_peak", "queue against last winter's highest demand", "75.8 / 45.004", q * 1000 / v["peak_mw"], "1.7", "times"),
 ("times_wider_peak", "the same on NESO's wider measure", "75.8 / 47.382", q * 1000 / v["wider_peak_mw"], "1.6", "times"),
 ("national_share", "share of the queue on the national network", "58.3 / 75.8", 100 * v["national_gw"] / q, "77", "%"),
 ("energy_share", "share held by energy and infrastructure developers", "(20 + 5.2) / 75.8", 100 * (v["energy_national_gw"] + v["energy_local_gw"]) / q, "33", "%"),
 ("operator_share", "what is left for firms that run data centres", "100 - 50 - 33.2", 100 - v["land_share"] - 100 * (v["energy_national_gw"] + v["energy_local_gw"]) / q, "17", "%"),
 ("cost_total", "cost of building the whole queue, billion pounds", "75.8 x 9.5", q * v["cost_per_mw"], "720", "billion pounds"),
 ("cost_gdp", "the same against UK output in 2025", "720.1 / 3,048.1", 100 * q * v["cost_per_mw"] * 1000 / v["gdp_2025"], "24", "%"),
 ("answered", "data centre projects that answered", "71 + 77", v["yes_projects"] + v["no_projects"], "148", "projects"),
 ("yes_gw", "decision claimed", "21,598 / 1,000", v["yes_mw"] / 1000, "21.6", "GW"),
 ("no_gw", "no decision", "29,590 / 1,000", v["no_mw"] / 1000, "29.6", "GW"),
 ("yes_share_projects", "decision claimed, share of the projects that answered", "71 / 148", 100 * v["yes_projects"] / (v["yes_projects"] + v["no_projects"]), "48", "%"),
 ("yes_share", "decision claimed, against the queue", "21,598 / 75,800", v["yes_mw"] / q / 10, "28", "%"),
 ("planning_it", "UK projects with a planning file, computing power", "11,705 / 1,000", built, "11.7", "GW"),
 ("planning_grid", "the same as grid connection", "11.705 / 0.75", built / r, "15.6", "GW"),
 ("planning_grid_low", "the same at the highest ratio", "11.705 / 0.83", built / v["grid_ratio_high"], "14.1", "GW"),
 ("planning_grid_high", "the same at the lowest ratio", "11.705 / 0.66", built / v["grid_ratio_low"], "17.7", "GW"),
 ("planning_share", "the same against the queue", "15.607 / 75.8", 100 * built / r / q, "21", "%"),
 ("announced_grid", "with projects only announced, as grid connection", "18.425 / 0.75", wide / r, "24.6", "GW"),
 ("market_it", "under construction or committed, computing power", "(242 + 2,084) / 1,000", market, "2.3", "GW"),
 ("market_grid", "the same as grid connection", "2.326 / 0.75", market / r, "3.1", "GW"),
 ("market_share", "the same against the queue", "3.101 / 75.8", 100 * market / r / q, "4", "%"),
 ("commit_gw", "commitment or construction reported, at most", "58.3 - 20.0 - 28.0", commit, "10.3", "GW"),
 ("commit_share", "the same against the queue, at most", "10.3 / 75.8", 100 * commit / q, "14", "%"),
 ("commit_projects", "projects that reported commitment or construction", "34 + 7, counted in Ofgem's chart", stage["commitment"] + stage["construction_started"], "41", "projects"),
 ("unknown_projects", "projects whose stage is not known", "counted in Ofgem's chart", stage["not_known"], "56", "projects"),
 ("counted_projects", "all projects in the chart", "sum of the stages", sum(stage.values()), "171", "projects"),
 ("connected_now", "data centres connected in 2025", "NESO's outlook", v["connected_2025"], "2.0", "GW"),
 ("connected_2036", "data centres connected in 2036, expected", "NESO's outlook", v["connected_2036"], "8.7", "GW"),
 ("connected_national", "data centres on the national network in 2025", "NESO's outlook", v["connected_national_2025"], "0.02", "GW"),
 ("added_2036", "expected new connections, 2026 to 2036", "8.743 - 2.877", v["connected_2036"] - v["connected_2026"], "5.9", "GW"),
 ("added_share", "the same against the queue", "5.866 / 75.8", 100 * (v["connected_2036"] - v["connected_2026"]) / q, "8", "%"),
 ("added_2030", "expected new connections by 2030, counted from 2026", "6.044 - 2.877", v["connected_2030"] - v["connected_2026"], "3.2", "GW"),
 ("added_2030_from_2025", "the same, counted from 2025", "6.044 - 2.019", v["connected_2030"] - v["connected_2025"], "4.0", "GW"),
 ("fee_drax_low", "proposed fee for Drax's 1.2 GW, low end, million pounds", "1,200 x 237,500", v["drax_gw"] * 1000 * v["fee_low"] / 1e6, "285", "million pounds"),
 ("fee_drax_high", "proposed fee for Drax's 1.2 GW, high end, million pounds", "1,200 x 712,500", v["drax_gw"] * 1000 * v["fee_high"] / 1e6, "855", "million pounds"),
]
bad = []
with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
    c = csv.writer(f, lineterminator="\n"); c.writerow(["id", "what", "formula", "value", "rounded", "unit", "in_the_paper"])
    for i, what, formula, value, printed, unit in RESULTS:
        places = len(printed.split(".")[1]) if "." in printed else 0
        ok = abs(value - float(printed)) <= 0.5 * 10 ** -places + 1e-9
        bad += [] if ok else [i]; c.writerow([i, what, formula, f"{value:.6g}", printed, unit, WORDS.get(i, printed)]); print(f"{'ok ' if ok else 'NO '} {what[:62]:<62} {formula[:34]:<34} {value:>12.4f}  = {printed} {unit}{' (' + WORDS[i] + ')' if i in WORDS else ''}")
top = max(peaks, key=lambda x: int(x["national_demand_mw"]))
if top["day"] != "2026-01-05": bad.append("peak day")
print(f"highest half hour of the 14 months on NESO's wider measure: {top['day']}, {top['national_demand_mw']} MW")
if abs(v["national_gw"] + v["local_gw"] - q) > 0.051 or v["national_projects"] + v["local_projects"] != v["queue_projects"]: bad.append("the two networks do not add up to the queue")
if sum(int(r["projects_national_network"]) for r in holders) != v["national_projects"] or sum(int(r["projects_local_networks"]) for r in holders) != v["local_projects"]: bad.append("the five groups of holders do not add up to the queue")
land = [r for r in holders if "land" in r["holder"].lower()]; unsure = sum(int(r["uncertain_national_network"]) + int(r["uncertain_local_networks"]) for r in land)
print(f"projects of landowners and site developers that Ofgem marks as sorted with uncertainty: {unsure} of {v['land_projects']:.0f}, {100 * unsure / v['land_projects']:.0f}%")
if sum(int(r["projects_national_network"]) + int(r["projects_local_networks"]) for r in land) != v["land_projects"] or abs(100 * unsure / v["land_projects"] - 20) > 2.5: bad.append("landowners and site developers")
if bad: sys.exit("NOT ALL FIGURES AGREE: " + ", ".join(bad))
print(f"All {len(RESULTS)} computed figures agree with the paper.")
