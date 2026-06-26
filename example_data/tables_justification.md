# SafeGraph Open Census Data Table Justification

This document justifies and explains the presence and analytical value of each table category in the SafeGraph Open Census dataset.

---

## Table Topic Justifications

### 1. Age and Sex (`B01`)
*   **Tables**: `2019_CBG_B01`, `2020_CBG_B01`
*   **Justification**: Provides the baseline distribution of the population across age groups (e.g., under 5 years, school-age, elderly) and gender. Essential for public health planning, school system sizing, and marketing analyses.

### 2. Race and Ethnicity (`B02`, `B03`)
*   **Tables**: `2019_CBG_B02`, `2019_CBG_B03`, `2020_CBG_B02`, `2020_CBG_B03`
*   **Justification**: Details the racial make-up and Hispanic/Latino origin breakdown. Critical for ensuring civil rights compliance, analyzing systemic equity, and understanding local neighborhood compositions.

### 3. Geographical Mobility (`B07`)
*   **Tables**: `2019_CBG_B07`, `2020_CBG_B07`
*   **Justification**: Tracks whether residents lived in the same house one year ago, or moved from another county, state, or country. Helps urban planners and economists analyze migration trends and real estate market pressure.

### 4. Commuting and Transport (`B08`)
*   **Tables**: `2019_CBG_B08`, `2020_CBG_B08`
*   **Justification**: Details workers' means of transportation to work (e.g., driving alone, public transit, walking) and travel times. Invaluable for public transit planning, infrastructure design, and emissions modeling.

### 5. Household and Families (`B09`, `B11`, `B12`)
*   **Tables**: `2019_CBG_B09`, `2019_CBG_B11`, `2019_CBG_B12`, `2020_CBG_B09`, `2020_CBG_B11`, `2020_CBG_B12`
*   **Justification**: Outlines household structures (living alone, married couples, single parents) and marital status. Used by social researchers and developers to understand child care needs and household stability.

### 6. Education and Schooling (`B14`, `B15`)
*   **Tables**: `2019_CBG_B14`, `2019_CBG_B15`, `2020_CBG_B14`, `2020_CBG_B15`
*   **Justification**: Tracks school enrollment (nursery through graduate school) and final educational attainment. Serves as a primary indicator for regional economic potential and workforce readiness.

### 7. Language and English Ability (`B16`)
*   **Tables**: `2019_CBG_B16`, `2020_CBG_B16`
*   **Justification**: Documents languages spoken at home and the proficiency level in English. Critical for local governments to design language assistance services and multilingual communications.

### 8. Income, Poverty, and Veteran Status (`B17`, `B19`, `B20`, `B21`)
*   **Tables**: `2019_CBG_B17`, `2019_CBG_B19`, `2019_CBG_B20`, `2019_CBG_B21`, `2020_CBG_B17`, `2020_CBG_B19`, `2020_CBG_B20`, `2020_CBG_B21`
*   **Justification**: Maps household income bands, worker earnings, veteran representation, and families living below the poverty line. Core socioeconomic indicators used to direct federal/state aid and analyze inequality.

### 9. Food Stamps/SNAP (`B22`)
*   **Tables**: `2019_CBG_B22`, `2020_CBG_B22`
*   **Justification**: Shows the number of households receiving food assistance. Represents a vital metric for tracking food insecurity and evaluating local welfare needs.

### 10. Employment Status and Industry (`B23`, `B24`)
*   **Tables**: `2019_CBG_B23`, `2019_CBG_B24`, `2020_CBG_B23`, `2020_CBG_B24`
*   **Justification**: Details labor force participation rates, employment, and worker classes (private, public, self-employed). Crucial for economic health diagnostic studies.

### 11. Housing Units (`B25`)
*   **Tables**: `2019_CBG_B25`, `2020_CBG_B25`
*   **Justification**: Documents housing density, occupancy vs. vacancy, owner vs. renter status, and housing values/rents. Highly valuable for studying housing affordability and real estate dynamics.

### 12. Health Insurance and Technology (`B27`, `B28`)
*   **Tables**: `2019_CBG_B27`, `2019_CBG_B28`, `2020_CBG_B27`, `2020_CBG_B28`
*   **Justification**: Captures computer ownership, internet access types, and health insurance coverage by age. Essential for analyzing the digital divide and healthcare access gaps.

### 13. Redistricting Data (`REDISTRICTING`)
*   **Tables**: `2020_REDISTRICTING_CBG_DATA`
*   **Justification**: Contains decennial redistricting counts used for legislative seat apportionment and boundary drawing.

### 14. Geometries (`GEOMETRY`)
*   **Tables**: `2019_CBG_GEOMETRY`, `2019_CBG_GEOMETRY_WKT`, `2020_CBG_GEOMETRY_WKT`
*   **Justification**: Polygons and Well-Known Text (WKT) shapes representing Census Block Group boundaries. Essential for rendering GIS map layers and performing spatial/distance analyses.
