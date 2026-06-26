# SafeGraph Open Census Data Naming Conventions

This document explains the naming conventions used for the database tables and columns in the SafeGraph Open Census dataset.

---

## 1. Table Naming Structure (e.g., `2019_CBG_B25`)

Table names follow a segmented structure indicating the release vintage, geographic granularity, and topic prefix:

$$\text{[Year]\_[Granularity]\_[Topic Prefix]}$$

*   **Year (`2019`, `2020`, etc.)**: The release year of the American Community Survey (ACS) 5-year estimate (or Decennial Census Redistricting Files).
*   **Granularity (`CBG`)**: Stands for **Census Block Group**, the geographic resolution of the metrics. A Census Block Group is the smallest geographical unit for which the Census Bureau publishes sample data.
*   **Topic Prefix (`B25`, `B01`, etc.)**: Corresponds to the Census Bureau table ID prefix grouping related attributes (e.g., `B25` for housing, `B01` for age and sex).

---

## 2. Column/Field Naming Structure (e.g., `B25002E1` / `B25002M1`)

Field names represent specific demographic attributes and include information about the subject, metric type, and hierarchy level:

$$\text{[Table Number][Type][Index]}$$

*   **Table Number (`B25002`)**: The identifier for the specific Census table (e.g., table `B25002` is "Occupancy Status").
*   **Type (`E` / `M`)**: Indicates whether the metric is a calculated statistic or a measure of error:
    *   **`E` (Estimate)**: The estimated value representing the metric (e.g., total count, percentage).
    *   **`M` (Margin of Error)**: The margin of error (typically at the 90% confidence level) associated with that estimate.
*   **Index (`1`, `2`, `3`, etc.)**: The sequence/position of the field in the table's demographic hierarchy (e.g., `1` for "Total", `2` for "Occupied", `3` for "Vacant").

### Example Breakdown: `B25002M1`
- **`B25`**: Housing-related topic prefix.
- **`B25002`**: specific table "Occupancy Status".
- **`M`**: Margin of Error.
- **`1`**: First field level (Total).
- **Meaning**: The Margin of Error for the total housing units count in the Census Block Group.
