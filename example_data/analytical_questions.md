# Sample Analytical Questions for SafeGraph Open Census Data

This document presents 10 analytical research questions that can be explored and answered by querying this dataset.

---

### 1. Income and the Digital Divide
*   **Question**: Does a higher household income correlate with higher rates of broadband internet access and computer ownership at the Census Block Group level?
*   **Data Required**:
    *   `B19` (Household Income)
    *   `B28` (Types of Computers and Internet Access)
*   **Analytical Approach**: Calculate correlation coefficients between median household income bands and the percentage of households with subscription broadband.

### 2. Commuting Modes and Travel Times
*   **Question**: What is the relationship between the share of workers using public transit (or walking/biking) versus driving alone, and their average commute times?
*   **Data Required**:
    *   `B08` (Sex of Workers by Place of Work / Commuting Means and Travel Time)
*   **Analytical Approach**: Segment Block Groups by dominant transit mode and compare average travel times to work.

### 3. Food Security and Poverty Alignment
*   **Question**: What proportion of households living below the federal poverty line in a given county are enrolled in the SNAP (Food Stamps) program?
*   **Data Required**:
    *   `B17` (Poverty Status of Families)
    *   `B22` (Receipt of Food Stamps/SNAP)
*   **Analytical Approach**: Map SNAP participation rates against poverty rates to identify geographic areas with low program uptake despite high poverty levels.

### 4. Educational Attainment and Labor Force Dynamics
*   **Question**: In neighborhoods where more than 40% of adults hold a Bachelor's degree or higher, how does the labor force participation and unemployment rate compare to neighborhoods where the rate is under 15%?
*   **Data Required**:
    *   `B15` (Educational Attainment)
    *   `B23` (Employment Status)
*   **Analytical Approach**: Group Block Groups by degree attainment brackets and calculate mean unemployment/participation rates for each bracket.

### 5. Multilingual Outreach Priority Index
*   **Question**: Which Census Block Groups have more than 20% of households speaking a language other than English at home and being categorized as "limited English speaking"?
*   **Data Required**:
    *   `B16` (Age by Language Spoken at Home) or `C16` (Household Language by English Speaking Status)
*   **Analytical Approach**: Query for Spanish, Indo-European, or Asian language households with limited English speaking status to prioritize translation services.

### 6. Health Insurance Disparities by Age Cohort
*   **Question**: How does health insurance coverage (public vs. private vs. uninsured) compare between children (under 19 years) and seniors (65+ years) across different income levels?
*   **Data Required**:
    *   `B27` (Health Insurance Coverage by Age)
    *   `B19` (Household Income)
*   **Analytical Approach**: Pivot insurance status percentages by age groups, filtered or segmented by household income groups.

### 7. Child Poverty and Family Structure
*   **Question**: Is there a spatial correlation between neighborhoods with high percentages of single-parent households and high rates of child poverty?
*   **Data Required**:
    *   `B09` (Children by Family Type and Age)
    *   `B11` (Household Type)
    *   `B17` (Poverty Status of Families)
*   **Analytical Approach**: Run a spatial regression or correlation analysis comparing single-mother/single-father family ratios against children living in poverty.

### 8. Neighborhood Migration and Housing Valuations
*   **Question**: Do neighborhoods experiencing high geographical inflows (renters or owners moving in from other counties/states in the past year) show higher housing values or rental prices?
*   **Data Required**:
    *   `B07` (Geographical Mobility)
    *   `B25` (Housing occupancy, tenure, and values)
*   **Analytical Approach**: Compare the percentage of "moved in past year" residents with median home value and median contract rent across Census Block Groups.

### 9. Decennial Race Shifts vs. ACS Estimates
*   **Question**: How does the distribution of individuals identifying as "Some Other Race alone" in the 2020 Decennial Redistricting data compare to the 5-year ACS race estimates?
*   **Data Required**:
    *   `2020_REDISTRICTING_CBG_DATA` (field `P0010008` - Some Other Race)
    *   `2019_CBG_B02` or `2020_CBG_B02` (field `B02001e7` - Some Other Race alone)
*   **Analytical Approach**: Calculate the delta between decennial count shares and ACS estimate shares per Block Group.

### 10. Out-of-County Commuters and Remote Work
*   **Question**: What percentage of workers commute to jobs located outside their county of residence, and does a higher rate of out-of-county commuting associate with a lower percentage of people working from home?
*   **Data Required**:
    *   `B08` (Place of Work and Commuting Modes)
*   **Analytical Approach**: Calculate the ratio of workers commuting out-of-county vs. those working in-county, and correlate with the share of workers classified as "Worked at home".
