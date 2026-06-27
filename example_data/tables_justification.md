# SafeGraph Open Census Data Table Justification

This document justifies and explains the presence and analytical value of each table category in the SafeGraph Open Census dataset, structured hierarchically by core domain.

---

## 1. Demographic Core (Denominators)

Demographic base metrics representing population characteristics. These serve as denominators for rate calculations.

### Age and Sex (`B01`)
*   **Tables**: `2019_CBG_B01`, `2020_CBG_B01`
*   **Justification**: Baseline distribution across age cohorts (e.g., under 5 years, school-age, elderly) and gender. Key for public health planning, school system sizing, and marketing analyses.

### Race (`B02`)
*   **Tables**: `2019_CBG_B02`, `2020_CBG_B02`
*   **Justification**: Racial composition of the total population. Critical for equity analysis, civil rights compliance, and neighborhood diversity studies.

### Hispanic Or Latino Origin By Race (`B03`)
*   **Tables**: `2019_CBG_B03`, `2020_CBG_B03`
*   **Justification**: Hispanic or Latino origin breakdown of the total population. Key for demographics, civil rights compliance, and cultural studies.

---

## 2. Socioeconomic Security & Welfare

Measures of financial capacity, labor contribution, and public assistance dependency.

### Poverty Status (`B17`)
*   **Tables**: `2019_CBG_B17`, `2020_CBG_B17`
*   **Justification**: Families and individuals living below the poverty level. Critical for identifying high-need neighborhoods and allocating public assistance.

### Household Income (`B19`)
*   **Tables**: `2019_CBG_B19`, `2020_CBG_B19`
*   **Justification**: Household income bands and median income. A primary economic indicator for market research, housing affordability, and neighborhood wealth.

### Earnings (`B20`)
*   **Tables**: `2019_CBG_B20`, `2020_CBG_B20`
*   **Justification**: Individual earnings by sex. Useful for gender pay gap analysis, occupational studies, and localized economic modeling.

### Veteran Status (`B21`)
*   **Tables**: `2019_CBG_B21`, `2020_CBG_B21`
*   **Justification**: Veteran status of the civilian population by age and sex. Vital for designing veterans' health, housing, and integration programs.

### Nutritional Assistance / SNAP (`B22`)
*   **Tables**: `2019_CBG_B22`, `2020_CBG_B22`
*   **Justification**: Households receiving food assistance. A primary indicator for nutritional security and welfare dependency levels.

### Own Children & Employment Status (`B23`)
*   **Tables**: `2019_CBG_B23`, `2020_CBG_B23`
*   **Justification**: Labor participation and employment status of mothers with own children under 18 years. Crucial for child care planning and maternal labor studies.

### Class of Worker (`B24`)
*   **Tables**: `2019_CBG_B24`, `2020_CBG_B24`
*   **Justification**: Distribution of workers across private, public, and self-employed sectors. Essential for economic vitality diagnostics.

---

## 3. Social & Educational Structures

Metrics representing family units, marriage, education, and language communication capacity.

### Own Children & Family Type (`B09`)
*   **Tables**: `2019_CBG_B09`, `2020_CBG_B09`
*   **Justification**: Family type and age breakdown of children. Essential for school enrollment planning, child care programs, and family structure research.

### Household Type (`B11`)
*   **Tables**: `2019_CBG_B11`, `2020_CBG_B11`
*   **Justification**: Household compositions, including living alone and multi-generational units. Key to analyzing housing needs and social isolation.

### Marital Status (`B12`)
*   **Tables**: `2019_CBG_B12`, `2020_CBG_B12`
*   **Justification**: Marital status by age and sex. Helpful for sociological research, family support systems, and household formation planning.

### School Enrollment (`B14`)
*   **Tables**: `2019_CBG_B14`, `2020_CBG_B14`
*   **Justification**: School enrollment rates from nursery through graduate level. Essential for educational resource allocation and school district planning.

### Educational Attainment (`B15`)
*   **Tables**: `2019_CBG_B15`, `2020_CBG_B15`
*   **Justification**: Highest level of education attained. A leading metric for assessing regional workforce quality and labor capability.

### Language & English Proficiency (`B16`)
*   **Tables**: `2019_CBG_B16`, `2020_CBG_B16`
*   **Justification**: Languages spoken at home and English speaking capabilities. Crucial for designing local government translation services and community outreach.

---

## 4. Housing & Infrastructure Access

Metrics detailing physical shelters, digital connectivity, and healthcare security.

### Housing Units (`B25`)
*   **Tables**: `2019_CBG_B25`, `2020_CBG_B25`
*   **Justification**: Density, vacancy, owner-to-renter ratio, and home valuations/rents. Invaluable for studying housing affordability and development trends.

### Health Insurance Coverage (`B27`)
*   **Tables**: `2019_CBG_B27`, `2020_CBG_B27`
*   **Justification**: Health insurance coverage rates by type. Important for health policy planning, assessing coverage gaps, and planning community healthcare.

### Computers and Internet in Household (`B28`)
*   **Tables**: `2019_CBG_B28`, `2020_CBG_B28`
*   **Justification**: Technology ownership in households, highlighting the digital divide. Critical for digital equity initiatives and educational access.

---

## 5. Geographic & Administrative Boundaries

Boundary shapes, migration, commuting patterns, and political divisions.

### Spatial Boundaries & Geometries (`GEOMETRY`)
*   **Tables**: `2019_CBG_GEOMETRY`, `2019_CBG_GEOMETRY_WKT`, `2020_CBG_GEOMETRY_WKT`
*   **Justification**: Geographic polygons and Well-Known Text (WKT) shapes representing CBG boundaries, supporting GIS mapping and spatial proximity analysis.

### Geographical Mobility (`B07`)
*   **Tables**: `2019_CBG_B07`, `2020_CBG_B07`
*   **Justification**: Year-over-year moving and migration patterns. Helps trace population shifts, demographic dynamics, and urban growth.

### Commuting & Place of Work (`B08`)
*   **Tables**: `2019_CBG_B08`, `2020_CBG_B08`
*   **Justification**: Workers' means of transportation and place of work. Crucial for transportation planning, public transit design, and traffic congestion analysis.

### Legislative Redistricting (`REDISTRICTING`)
*   **Tables**: `2020_REDISTRICTING_CBG_DATA`
*   **Justification**: Decennial census counts used for legislative apportionment and political boundary drawing.
