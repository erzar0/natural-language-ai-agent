# SafeGraph Open Census Data Table Justification

This document justifies and explains the presence and analytical value of each table category in the SafeGraph Open Census dataset, structured hierarchically by core domain.

---

## 1. Demographic Core (Denominators)

Demographic base metrics representing population characteristics. These serve as denominators for rate calculations.

### Age and Sex (`B01`)
*   **Tables**: `2019_CBG_B01`, `2020_CBG_B01`
*   **Justification**: Baseline distribution across age cohorts (e.g., under 5 years, school-age, elderly) and gender. Key for public health planning, school system sizing, and marketing analyses.

### Race and Ethnicity (`B02`, `B03`)
*   **Tables**: `2019_CBG_B02`, `2019_CBG_B03`, `2020_CBG_B02`, `2020_CBG_B03`
*   **Justification**: Racial composition and Hispanic/Latino origin breakdown. Critical for equity analysis, civil rights compliance, and neighborhood diversity studies.

---

## 2. Socioeconomic Security & Welfare

Measures of financial capacity, labor contribution, and public assistance dependency.

### Household Economics & Poverty (`B17`, `B19`, `B20`, `B21`)
*   **Tables**: `2019_CBG_B17`, `2019_CBG_B19`, `2019_CBG_B20`, `2019_CBG_B21`, `2020_CBG_B17`, `2020_CBG_B19`, `2020_CBG_B20`, `2020_CBG_B21`
*   **Justification**: Household income bands, individual earnings, veteran status, and poverty levels. Core metrics used to direct social aid and study regional inequality.

### Nutritional Assistance / SNAP (`B22`)
*   **Tables**: `2019_CBG_B22`, `2020_CBG_B22`
*   **Justification**: Households receiving food assistance. A primary indicator for nutritional security and welfare dependency levels.

### Labor Force & Employment Class (`B23`, `B24`)
*   **Tables**: `2019_CBG_B23`, `2019_CBG_B24`, `2020_CBG_B23`, `2020_CBG_B24`
*   **Justification**: Labor participation rates, employment levels, and classes of work (private sector, government, self-employed). Essential for economic vitality diagnostics.

---

## 3. Social & Educational Structures

Metrics representing family units, marriage, education, and language communication capacity.

### Household & Family Units (`B09`, `B11`, `B12`)
*   **Tables**: `2019_CBG_B09`, `2019_CBG_B11`, `2019_CBG_B12`, `2020_CBG_B09`, `2020_CBG_B11`, `2020_CBG_B12`
*   **Justification**: Grouped to model household compositions (living alone, single parents, married couples), marital status, and presence of children. Key to analyzing child care needs and household stability.

### Education & Attainment (`B14`, `B15`)
*   **Tables**: `2019_CBG_B14`, `2019_CBG_B15`, `2020_CBG_B14`, `2020_CBG_B15`
*   **Justification**: School enrollment rates (nursery through graduate level) and highest educational attainment. Primary indicators for long-term regional labor capabilities.

### Language & English Proficiency (`B16`)
*   **Tables**: `2019_CBG_B16`, `2020_CBG_B16`
*   **Justification**: Languages spoken at home and English speaking capabilities. Crucial for designing local government translation services and community outreach.

---

## 4. Housing & Infrastructure Access

Metrics detailing physical shelters, digital connectivity, and healthcare security.

### Housing Units (`B25`)
*   **Tables**: `2019_CBG_B25`, `2020_CBG_B25`
*   **Justification**: Density, vacancy, owner-to-renter ratio, and home valuations/rents. Invaluable for studying housing affordability and development trends.

### Digital & Health Infrastructure (`B27`, `B28`)
*   **Tables**: `2019_CBG_B27`, `2019_CBG_B28`, `2020_CBG_B27`, `2020_CBG_B28`
*   **Justification**: Health insurance coverage and household technology ownership (computers, internet). Used to study access barriers and the digital divide.

---

## 5. Geographic & Administrative Boundaries

Boundary shapes, migration, commuting patterns, and political divisions.

### Spatial Boundaries & Geometries (`GEOMETRY`)
*   **Tables**: `2019_CBG_GEOMETRY`, `2019_CBG_GEOMETRY_WKT`, `2020_CBG_GEOMETRY_WKT`
*   **Justification**: Geographic polygons and Well-Known Text (WKT) shapes representing CBG boundaries, supporting GIS mapping and spatial proximity analysis.

### Mobility & Commuting Flow (`B07`, `B08`)
*   **Tables**: `2019_CBG_B07`, `2019_CBG_B08`, `2020_CBG_B07`, `2020_CBG_B08`
*   **Justification**: Year-over-year moving statistics and worker commuting means/travel times. Helps trace population flows and transport planning.

### Legislative Redistricting (`REDISTRICTING`)
*   **Tables**: `2020_REDISTRICTING_CBG_DATA`
*   **Justification**: Decennial census counts used for legislative apportionment and political boundary drawing.
