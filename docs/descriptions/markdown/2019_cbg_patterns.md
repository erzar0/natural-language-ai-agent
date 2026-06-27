# Table: 2019_CBG_PATTERNS

- **Title**: 2019 Cbg Patterns
- **Database**: US_OPEN_CENSUS_DATA__NEIGHBORHOOD_INSIGHTS__FREE_DATASET
- **Schema**: PUBLIC

## Columns & Fields

| Column Name                | Field Title              | Description                                                        |
| -------------------------- | ------------------------ | ------------------------------------------------------------------ |
| `CENSUS_BLOCK_GROUP`       | Census Block Group       | The unique 12-digit FIPS code for the Census Block Group.          |
| `DATE_RANGE_START`         | Start Date               | Start timestamp of the observation range.                          |
| `DATE_RANGE_END`           | End Date                 | End timestamp of the observation range.                            |
| `RAW_VISIT_COUNT`          | Raw Visit Count          | Total number of visits observed during the time range.             |
| `RAW_VISITOR_COUNT`        | Raw Visitor Count        | Number of unique visitors observed during the time range.          |
| `VISITOR_HOME_CBGS`        | Visitor Home CBGs        | JSON map indicating the home census block groups of visitors.      |
| `VISITOR_WORK_CBGS`        | Visitor Work CBGs        | JSON map indicating the work census block groups of visitors.      |
| `DISTANCE_FROM_HOME`       | Distance From Home       | Median distance from home traveled by visitors (in meters).        |
| `RELATED_SAME_DAY_BRAND`   | Related Same Day Brand   | Brands visited on the same day as visiting this block group.       |
| `RELATED_SAME_MONTH_BRAND` | Related Same Month Brand | Brands visited within the same month as visiting this block group. |
| `TOP_BRANDS`               | Top Brands               | Top brands most frequently visited by visitors.                    |
| `POPULARITY_BY_HOUR`       | Popularity By Hour       | Array containing relative popularity counts per hour of day.       |
| `POPULARITY_BY_DAY`        | Popularity By Day        | JSON map containing relative popularity counts per day of week.    |
