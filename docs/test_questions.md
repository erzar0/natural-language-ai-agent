# Evaluation Questions for Agent Testing

This suite of test questions covers a range of Census topics and geographic targets. They are used to verify the end-to-end performance of the planning agent, SQL generator, and LangGraph workflow.

---

## 1. Demographics & Total Population
*   **Question:** What is the total population of Colbert County, Alabama in 2019?
*   **Target Tables:** `2019_CBG_B01`, `2019_METADATA_CBG_FIPS_CODES`
*   **Key Columns:** `B01001e1` (total estimate), `CENSUS_BLOCK_GROUP`
*   **Expected Logic:** Join on state and county FIPS predicates mapped to Colbert County, AL (`STATE_FIPS='01'`, `COUNTY_FIPS='033'`), and SUM the total population.

---

## 2. Household Income
*   **Question:** What is the median household income in Travis County, Texas in 2019?
*   **Target Tables:** `2019_CBG_B19`, `2019_METADATA_CBG_FIPS_CODES`
*   **Key Columns:** `B19013e1` (median income estimate), `CENSUS_BLOCK_GROUP`
*   **Expected Logic:** Filter for Travis County, TX (`STATE_FIPS='48'`, `COUNTY_FIPS='453'`), and calculate the average or median across the block groups.

---

## 3. Language & Multilingual Cohorts
*   **Question:** How many households speak Spanish in Colbert County, Alabama in 2019?
*   **Target Tables:** `2019_CBG_B16` (or appropriate language table), `2019_METADATA_CBG_FIPS_CODES`
*   **Key Columns:** `B16001e2` (Spanish speakers estimate) or equivalent, `CENSUS_BLOCK_GROUP`
*   **Expected Logic:** SUM the Spanish-speaking household counts filtered by Colbert County, AL.

---

## 4. SNAP (Food Stamps) & Poverty
*   **Question:** What is the total number of households receiving SNAP (Food Stamps) in Travis County, Texas in 2019?
*   **Target Tables:** `2019_CBG_B22`, `2019_METADATA_CBG_FIPS_CODES`
*   **Key Columns:** `B22001e2` (receipt of SNAP estimate), `CENSUS_BLOCK_GROUP`
*   **Expected Logic:** Filter Travis County, TX, and SUM the households receiving food stamps.
