# Executive dashboard

Open **SupplyChain.pbip** in Power BI Desktop and refresh the embedded TMDL import partitions. The project includes the base-theme resource and no machine-specific cache. See [Microsoft's project documentation](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) and the [Persian setup guide](../START_FA.md).

| Page | Decision | Scope |
|---|---|---|
| Executive Overview | Which balances need investigation? | Independent purchasing and stock totals |
| Procurement Performance | How did completed purchases change? | 42 months, including zero activity. Only 2012 and 2013 are full years |
| Supplier Performance & Risk | Who merits review? | 79 vendors. Fixed full-period benchmarks compare received/ordered and rejected/received |
| Inventory Management | Which stock warrants a movement review? | 228 positive balances with positive cost. A flag values the entire balance |
| Inventory Optimization | Which items may run out first? | 102 eligible products, including three zero balances. Lead gap is a subset of funding |
| Working Capital & Financial Impact | What happens when assumptions change? | Five policies, seven stress outcomes for the full plan and 25 rate combinations |

## Model design

Seven independent import tables retain the grain of their source exports. Buying has one record per month, Vendors one per active supplier, Inventory one per valued product and Planning one per eligible product. Planning joins stages 19 and 20 one-to-one on product ID. Policies has one row per cut percentage, Stress one per full-plan scenario and Rates one per policy and annual rate. Alternative outcomes return blank at multirow totals. The year slicer cannot filter vendors because no vendor-month key exists. Selecting a category on one population leaves other populations unchanged.

The 33 measures are defined in the model and listed in [Measures.dax](Measures.dax). Portfolio flags are calculated before report filters. Plan percentages apply to units above each product's highest target. All policies fund baseline shortfalls. The annual 20% card assumes the full reduction persists for a year. Negative effects indicate higher investment or expense. The model cannot establish cash savings, realized service or obsolescence.

## Validation

The reference build reconciles monthly and vendor amounts, checks product keys and recomputes policy totals. The report JSON, project shortcut and model pointer files passed structural schema checks. Desktop rendering and DAX engine execution require Windows verification. See the [standalone preview](../Preview.html) for a separate, fixed reference summary.

## Recovery

The alternate entry point is `SupplyChain.Report/definition.pbir`. In a blank PBIX, paste `Recovery/RestoreModel.tmdl` into TMDL view, Apply and Refresh to reconstruct the model. The six report pages remain in the PBIP project. The seven model CSVs and a DAX totals query accompany the recovery script.
