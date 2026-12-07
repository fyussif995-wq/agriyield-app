# Data dictionary

`data/raw_data/crop_yield.csv` (1,000,000 rows). The dataset appears synthetic and is not specific to Ghana.

| Column | Description | Type | Used by the models |
|---|---|---|---|
| Region | North, South, East or West | Categorical | No (no effect found) |
| Soil_Type | Sandy, Clay, Loam, Silt, Peaty, Chalky | Categorical | No (no effect found) |
| Crop | Maize, Rice, Wheat, Barley, Cotton, Soybean | Categorical | No (no effect found); used for advisor notes |
| Rainfall_mm | Seasonal rainfall, 100 to 1000 mm | Numeric | Yes |
| Temperature_Celsius | Average temperature, 15 to 40 C | Numeric | Yes |
| Fertilizer_Used | Fertiliser applied (True/False, stored as 1/0) | Boolean | Yes |
| Irrigation_Used | Irrigation used (True/False, stored as 1/0) | Boolean | Yes |
| Weather_Condition | Sunny, Rainy or Cloudy | Categorical | No (no effect found) |
| Days_to_Harvest | Days from planting to harvest | Numeric | No (no effect found) |
| Yield_tons_per_hectare | Yield in tonnes per hectare | Target (regression) | Target |
| Low_Yield | 1 if yield is below 3.0 t/ha (created) | Target (classification) | Target |

**Cleaning:** 231 rows with negative yields (impossible) are removed. There are no missing values or duplicates.
