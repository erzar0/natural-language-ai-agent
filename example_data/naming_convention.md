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

---

## 3. How Census Block Group (CBG) IDs Work

A Census Block Group ID (e.g., `CENSUS_BLOCK_GROUP` column) is a unique **12-digit FIPS code** that represents a specific geographic area defined by the US Census Bureau. It is structured hierarchically:

$$\text{[State (2 digits)] + [County (3 digits)] + [Tract (6 digits)] + [Block Group (1 digit)]}$$

### Example Breakdown: `010010201001`
- **`01` (digits 1–2)**: State FIPS code (e.g., `01` represents Alabama).
- **`001` (digits 3–5)**: County FIPS code (e.g., `001` represents Autauga County).
- **`020100` (digits 6–11)**: Census Tract number (e.g., Tract `0201.00`).
- **`1` (digit 12)**: The specific Block Group number (e.g., Block Group `1`).

---

## 4. Decennial Census Redistricting Naming Conventions (e.g., `P0010008`)

Redistricting tables (such as `2020_REDISTRICTING_CBG_DATA`) follow the Decennial Census Public Law 94-171 format, which uses a different coding scheme than the American Community Survey (ACS):

$$\text{[Table Prefix (e.g., P001)] + [Sequence ID (4 digits)]}$$

*   **Table Prefix (`P001`)**: The specific summary table ID (e.g., `P001` represents the "Race" table, and `P002` represents "Hispanic or Latino, and not Hispanic or Latino by Race").
*   **Sequence ID (`0008`)**: The numeric index of the demographic field within the table.

### Example Breakdown: `P0010008`
- **`P001`**: Summary Table 1 ("Race").
- **`0008`**: Field index 8.
- **Meaning**: The count of individuals who identified with a single race category categorized as **"Some Other Race alone"** (not identifying as White, Black, Asian, Native American, or Pacific Islander alone).

---

## 5. Interpreting MTFCC in the Geometry Dataset

This section explains the MAF/TIGER Feature Class Code (MTFCC) used in the spatial/geometry tables.

### Definition
*   **MTFCC (MAF/TIGER Feature Class Code):** A 5-digit code defined by the US Census Bureau to classify and describe geographic objects or features.

### Usage in this Dataset
In the geometry tables (e.g., `2019_CBG_GEOMETRY`), the `MTFCC` column is set to:
*   **`G5030`**: The standard census classification code designating a **Census Block Group** boundary.

---

## 6. Table Prefix Differences: Base (B) vs. Collapsed (C) Tables

American Community Survey (ACS) tables are prefixed with either `B` or `C`, which indicate the level of demographic detail provided:
*   **Base Tables (`B` Prefix, e.g., `2019_CBG_B01`)**: These are standard, detailed tables containing highly granular demographic categories (e.g., age breakdowns grouped into 40+ specific cohorts).
*   **Collapsed Tables (`C` Prefix, e.g., `2019_CBG_C02`)**: These are simplified/collapsed versions of base tables. They aggregate categories into broader groups (e.g., race groups collapsed to fewer main categories) to make the data easier to query and analyze, or to protect privacy in less populated areas.

---

## 7. Understanding Geometry Formats: Native Geometry vs. Well-Known Text (WKT)

The spatial boundaries of the Census Block Groups are stored in two formats to accommodate different GIS tools:
*   **Native Geometry Tables (e.g., `2019_CBG_GEOMETRY`)**: The boundary shapes are stored in Snowflake's native geospatial binary format under the `GEOMETRY` column, allowing direct geospatial database queries and indexing.
*   **Well-Known Text Tables (e.g., `2019_CBG_GEOMETRY_WKT`)**: The boundaries are stored as human-readable markup strings (WKT format, e.g., `MULTIPOLYGON (((-87.70 34.76, ...)))`) under the `GEOMETRY` column, making it easy to export or load boundaries into applications that do not natively support database-level geometry objects.
