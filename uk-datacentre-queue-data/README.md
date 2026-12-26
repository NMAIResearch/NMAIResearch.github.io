# Britain's Data Centre Grid Queue: Connection Offers and Claimed Investment Decisions (v0.2)

Data and programs of the paper at https://nmairesearch.com/uk-datacentre-queue.html. It compares the connection offers held by data centre projects on Britain's electricity grid with their claimed decisions and independent counts.

- **Offers:** 75.8 gigawatts (GW) in 373 projects, as the energy regulator Ofgem counted them in September and October 2026. That is 1.7 times last winter's highest demand on the national network.
- **Claimed decisions to invest:** 21.6 GW, by the projects' own answers to a voluntary survey of late 2025. Local networks were not asked.
- **Independent counts:** about 15.6 GW of UK projects in planning whose size and date a study could establish, and about 3.1 GW under construction or committed.

The figures do not show which projects will be built, and a project without a decision may simply be early. The sources were read on 24 December 2026.

## Contents

| File | Description |
|---|---|
| `figures.py` | Works out every computed figure of the paper and compares it with the printed value. |
| `figures.csv` | The 57 figures taken from sources, each with its date, source, address, place and the words of the source. |
| `results.csv` | The 35 computed figures, each with its formula, its value and the way the paper prints it. Written by `figures.py`. |
| `read_stage_chart.py` | Counts the projects in Ofgem's chart of stages, which has no numbers in its bars. |
| `ofgem_page_11_chart.png` | That chart, from page 11 of Ofgem's analysis of 7 December 2026. |
| `stages_national_network.csv` | The result: projects on the national network by year of connection and stage reported. Written by `read_stage_chart.py`. |
| `holders.csv` | Projects by kind of holder, from the charts on pages 13 and 18 of the same analysis. The sorting is Ofgem's best estimate from public information, and the last two columns count the projects for which it calls the sorting uncertain. `printed_by_ofgem` says which totals stand in its text; everything else was read from the charts. |
| `monthly_peaks_national_demand.csv` | The half hour with the highest demand in each month, November 2025 to 24 December 2026, on the wider measure of the system operator NESO. |
| `replies_to_ofgem.csv` | The 100 published files with replies to Ofgem's consultation of July 2026, by the number of the file: its words, and how often it mentions an investment decision. Four hold no readable text. |

## Reproduce the figures

```bash
python3 figures.py
python3 read_stage_chart.py
```

Both need Python 3 and nothing else. The last line of `figures.py` says whether all computed figures agree with the paper. If one does not, the program names it and ends with an error. To try another value, change it in `figures.csv` and run the program again. `read_stage_chart.py` accepts its own count only if it meets every total that Ofgem prints for the chart: 171 projects, 58 of them due in 2037, and 7 in construction.

## Reading the tables

- One gigawatt (GW) is 1,000 megawatts (MW). `MW of computing power` is the power the computers may draw, which is less than the grid connection. The paper divides it by 0.75, the middle value of 14 large UK sites in the Science Works study.
- The national network is the transmission network, and local networks are the distribution networks. The figures are for Great Britain, except UK output and the counts by Science Works, Computer Weekly and Savills, which cover the UK.
- The stages come from projects' replies to a compulsory request of March 2026. `not_known` stands for projects whose progress is unknown to Ofgem; some of them may be far advanced.
- Ofgem's text puts 89% of the projects on the national network after 2030. Its chart shows 136 of 171, which is 80%. The paper gives only their capacity, 52.6 GW, on which text and chart agree.

## Licence

The programs and tables: Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/

The chart and the words of Ofgem: Crown copyright 2026, Open Government Licence v3.0. The monthly peaks come from NESO's historic demand data and its daily update, under the NESO Open Data Licence. Supported by National Energy SO Open Data. The short passages from other sources belong to their publishers.
