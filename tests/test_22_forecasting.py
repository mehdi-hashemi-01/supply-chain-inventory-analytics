"""Quick numerical controls without database or external forecasting packages."""
from pathlib import Path
import importlib.util
import numpy as np
import pandas as pd

path = Path(__file__).resolve().parents[1] / "scripts" / "22_analyze_demand_forecasting.py"
spec = importlib.util.spec_from_file_location("stage22", path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

assert m.forecast([0,0,0], "MA3") is None
assert m.forecast([0,0,3,6,9], "Naive") is None  # only three post-first-sale observations
assert np.allclose(m.forecast([0,1,2,3,4], "MA3", 3), [3,3,3])
assert np.allclose(m.forecast([1,2,3,4], "Naive", 3), [4,4,4])
assert np.allclose(m.forecast([10]*30, "Holt-Winters", 3), [10]*3)
assert np.allclose(m.forecast([10]*30, "SARIMA(1,0,0)(0,1,0)[12]", 3), [10]*3)
assert np.allclose(m.forecast(list(range(1,13))*3, "Seasonal naive", 3), [1,2,3])
assert m.forecast([1,2,3,4], "Seasonal naive") is None
assert np.allclose(m.forecast([10,0,10,0,10,0], "Croston", 3), [5]*3)
assert np.allclose(m.forecast([10,0,10,0,10,0], "SBA", 3), [4.5]*3)
assert np.isclose(m.horizon_demand([30,31,31],35),35)
stat=m.metrics(pd.DataFrame({"product_id":[1,1],"actual":[0,0],"predicted":[1,0],"scale":[0,0]}))
assert np.isnan(stat["wape_pct"]) and np.isnan(stat["mase"])

# Distinguish absolute and signed error, including zero-volume cases.
d = pd.DataFrame({"product_id":[1,2],"actual":[8,2],"predicted":[5,3],"scale":[2,1]})
stat = m.metrics(d)
assert np.isclose(stat["mae"], 2)
assert np.isclose(stat["rmse"], np.sqrt(5))
assert np.isclose(stat["wape_pct"], 40)
assert np.isclose(stat["bias_pct"], -20)
assert np.isclose(stat["mase"], 1.25)
assert np.allclose(m.forecast([10,10,10,20], "SES", 2), [13,13])
assert np.isclose(m.horizon_demand([30,62,93],35),40)
# The seasonal comparator should use only the single matching SKU-month.
bt = pd.DataFrame({"scope":["Modeled"]*3, "split":["Holdout"]*3, "month":["2014-02"]*3,
                   "model":["MA3","MA3","Seasonal naive"], "product_id":[1,2,2],
                   "actual":[2,10,10], "predicted":[1,8,11], "scale":[1,1,1]})
pair = m.compare_windows(bt).set_index("model").loc["Seasonal naive"]
assert np.isclose(pair.ma3_same_rows_wape_pct,20) and np.isclose(pair.difference_pp,-10)
print("20 numerical controls passed.")
