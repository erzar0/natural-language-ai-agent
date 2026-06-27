# SafeGraph Open Census Dataset Table Relationships

This document visualizes and explains the relational structure, primary join keys, and metadata dependencies within the SafeGraph Open Census dataset.

## Entity-Relationship & Dependency Graph

![SafeGraph Open Census Dataset Table Relationships](file:///home/kyre/repos/ai_agent/example_data/tables_relationships.png)

---

## Relationship Breakdown & Join Rules

### 1. The Core Join Key (`CENSUS_BLOCK_GROUP`)
All primary data tables, spatial boundaries, and geographic helper tables are linked together using the 12-digit census FIPS code (`CENSUS_BLOCK_GROUP`):
*   **ACS Demographic tables** join with **Geometry** tables to plot population statistics on a map.
*   **Patterns tables** join with **ACS tables** to correlate neighborhood demographic profiles (e.g., median income) with visitation frequency.
*   **Geographic Data metadata** provides quick lookups for land area, water area, and centroids (latitude/longitude) for each block group.

### 2. Demographic Schema Metadata Lookup
Columns in the ACS demographic tables (such as `B01001e1`) are dynamically-coded codes. To resolve them to human-readable names:
*   Map the column name to `TABLE_ID` in `2019_METADATA_CBG_FIELD_DESCRIPTIONS` or `2020_METADATA_CBG_FIELD_DESCRIPTIONS`.
*   For the redistricting dataset, map column codes (e.g. `P0010001`) to `COLUMN_ID` in `2020_REDISTRICTING_METADATA_CBG_FIELD_DESCRIPTIONS`.

### 3. FIPS Segment Decoding
The `CENSUS_BLOCK_GROUP` value itself is hierarchical (State FIPS + County FIPS + Tract FIPS + Block Group ID). The first two digits (State FIPS) and the next three digits (County FIPS) map directly to `STATE_FIPS` and `COUNTY_FIPS` in the FIPS Codes metadata tables to retrieve State names and County names (e.g., `01` -> `Alabama`, `001` -> `Autauga County`).

---

## Example SQL Joins

Below are concrete examples of how to query and join these tables in Snowflake.

### Example A: Correlating Income (ACS) with Visitor Traffic (Patterns)
To analyze if census block groups with higher median household incomes receive more foot traffic:

```sql
SELECT 
    p.CENSUS_BLOCK_GROUP,
    p.RAW_VISIT_COUNT,
    p.RAW_VISITOR_COUNT,
    i.B19013e1 AS median_household_income
FROM "US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET"."PUBLIC"."2019_CBG_PATTERNS" p
JOIN "US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET"."PUBLIC"."2019_CBG_B19" i
  ON p.CENSUS_BLOCK_GROUP = i.CENSUS_BLOCK_GROUP
ORDER BY p.RAW_VISIT_COUNT DESC
LIMIT 10;
```

### Example B: Linking Demographics to Spatial Boundaries (Geometry)
To select the age and sex breakdown alongside spatial boundary coordinates for mapping:

```sql
SELECT 
    b.CENSUS_BLOCK_GROUP,
    b.B01001e1 AS total_population,
    b.B01001e2 AS male_population,
    b.B01001e26 AS female_population,
    g.GEOMETRY
FROM "US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET"."PUBLIC"."2019_CBG_B01" b
JOIN "US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET"."PUBLIC"."2019_CBG_GEOMETRY" g
  ON b.CENSUS_BLOCK_GROUP = g.CENSUS_BLOCK_GROUP
LIMIT 5;
```

### Example C: Resolving Geographic FIPS Segment Identifiers
To join block group geometries with the FIPS Code metadata to enrich results with human-readable County and State names:

```sql
SELECT 
    g.CENSUS_BLOCK_GROUP,
    f.STATE AS state_abbrev,
    f.COUNTY AS county_name,
    g.GEOMETRY
FROM "US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET"."PUBLIC"."2019_CBG_GEOMETRY" g
JOIN "US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET"."PUBLIC"."2019_METADATA_CBG_FIPS_CODES" f
  ON SUBSTRING(g.CENSUS_BLOCK_GROUP, 1, 2) = f.STATE_FIPS
 AND SUBSTRING(g.CENSUS_BLOCK_GROUP, 3, 3) = f.COUNTY_FIPS
LIMIT 5;
```
