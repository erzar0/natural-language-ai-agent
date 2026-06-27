"""Generate table relationships visualization using networkx and matplotlib."""

import logging
from pathlib import Path

import matplotlib  # pyrefly: ignore

matplotlib.use("Agg")  # Set headless backend before importing pyplot
import matplotlib.pyplot as plt  # pyrefly: ignore
import networkx as nx  # pyrefly: ignore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    # Create directed graph
    g = nx.DiGraph()

    # Define nodes with detailed schema metadata.
    # We show all columns with example values for every table.
    nodes = {
        (
            "ACS Demographic Tables\n"
            "e.g., 2019_CBG_B01\n"
            "-----------------------------\n"
            "Join Key: CENSUS_BLOCK_GROUP\n"
            "Sample Columns & Values:\n"
            "  - B01001e1: 1420 (Total Pop)\n"
            "  - B01001e2: 710 (Male Pop)\n"
            "  - B01001m1: 120 (Margin of Error)\n"
            "  - ... (7,500+ more fields)"
        ): {"cat": "core", "pos": (0, 2.6)},
        (
            "2020 Redistricting Data\n"
            "2020_REDISTRICTING_CBG_DATA\n"
            "-----------------------------\n"
            "Join Key: CENSUS_BLOCK_GROUP\n"
            "Sample Columns & Values:\n"
            "  - P0010001: 1580 (Total Pop)\n"
            "  - P0010003: 1100 (White Pop)\n"
            "  - P0010008: 50 (Other Race)\n"
            "  - ... (300+ more fields)"
        ): {"cat": "core", "pos": (0, 0.5)},
        (
            "2019 CBG Patterns\n"
            "2019_CBG_PATTERNS\n"
            "-----------------------------\n"
            "Join Key: CENSUS_BLOCK_GROUP\n"
            "All Columns & Values:\n"
            "  - DATE_RANGE_START: 1538352000\n"
            "  - DATE_RANGE_END: 1541030400\n"
            "  - RAW_VISIT_COUNT: 75122\n"
            "  - RAW_VISITOR_COUNT: 18314\n"
            "  - VISITOR_HOME_CBGS: {...}\n"
            "  - VISITOR_WORK_CBGS: {...}\n"
            "  - DISTANCE_FROM_HOME: 194724\n"
            "  - RELATED_SAME_DAY_BRAND: [...]\n"
            "  - RELATED_SAME_MONTH_BRAND: [...]\n"
            "  - TOP_BRANDS: [...]\n"
            "  - POPULARITY_BY_HOUR: [...]\n"
            "  - POPULARITY_BY_DAY: {...}"
        ): {"cat": "core", "pos": (0, -1.7)},
        (
            "Geometry & WKT Tables\n"
            "e.g., 2019_CBG_GEOMETRY (< 15 fields)\n"
            "-----------------------------\n"
            "Join Key: CENSUS_BLOCK_GROUP\n"
            "All Columns & Values:\n"
            "  - STATE_FIPS: '01'  - STATE: 'AL'\n"
            "  - COUNTY_FIPS: '081'- COUNTY: 'Lee'\n"
            "  - TRACT_CODE: '041600'\n"
            "  - BLOCK_GROUP: '1'\n"
            "  - MTFCC: 'G5030'\n"
            "  - GEOMETRY: (Polygon object)\n"
            "  - GEOMETRY_WKT: 'POLYGON(...)'"
        ): {"cat": "spatial", "pos": (7.0, 0.5)},
        (
            "Field Descriptions Metadata\n"
            "e.g., FIELD_DESCRIPTIONS\n"
            "-----------------------------\n"
            "Key: TABLE_ID / COLUMN_ID\n"
            "All Columns & Values:\n"
            "  - TABLE_ID: 'B01001e1' (Key)\n"
            "  - TABLE_NUMBER: 'B01001'\n"
            "  - TABLE_TITLE: 'Sex By Age'\n"
            "  - TABLE_TOPICS: 'Age and Sex'\n"
            "  - TABLE_UNIVERSE: 'Total pop'\n"
            "  - FIELD_LEVEL_1: 'Estimate'\n"
            "  - FIELD_LEVEL_2: 'SEX BY AGE'\n"
            "  - FIELD_LEVEL_3: 'Total pop'\n"
            "  - FIELD_LEVEL_4: 'Total'\n"
            "  - FIELD_LEVEL_5: null\n"
            "  - FIELD_LEVEL_6: null\n"
            "  - FIELD_LEVEL_7: null\n"
            "  - FIELD_LEVEL_8: null\n"
            "  - FIELD_LEVELL_9: null\n"
            "  - FIELD_LEVEL_10: null"
        ): {"cat": "meta", "pos": (-8.0, 1.2)},
        (
            "Geographic Data Metadata\n"
            "e.g., GEOGRAPHIC_DATA\n"
            "-----------------------------\n"
            "Join Key: CENSUS_BLOCK_GROUP\n"
            "All Columns & Values:\n"
            "  - AMOUNT_LAND: 4259428 (sqm)\n"
            "  - AMOUNT_WATER: 28435 (sqm)\n"
            "  - LATITUDE: 32.465832\n"
            "  - LONGITUDE: -86.489661"
        ): {"cat": "meta", "pos": (3.6, -2.9)},
        (
            "FIPS Codes Metadata\n"
            "e.g., FIPS_CODES\n"
            "-----------------------------\n"
            "Keys: STATE_FIPS, COUNTY_FIPS\n"
            "All Columns & Values:\n"
            "  - STATE: 'AL' (State Name)\n"
            "  - STATE_FIPS: '01'\n"
            "  - COUNTY_FIPS: '001'\n"
            "  - COUNTY: 'Autauga County'\n"
            "  - CLASS_CODE: 'H1'"
        ): {"cat": "meta", "pos": (-4.0, 3.5)},
    }

    for name, attr in nodes.items():
        g.add_node(name, **attr)

    # Re-map edge keys using new node names
    node_keys = list(nodes.keys())
    edges = [
        (node_keys[0], node_keys[3], "Joins on\nCENSUS_BLOCK_GROUP"),
        (node_keys[1], node_keys[3], "Joins on\nCENSUS_BLOCK_GROUP"),
        (node_keys[2], node_keys[3], "Joins on\nCENSUS_BLOCK_GROUP"),
        (node_keys[0], node_keys[4], "Column maps to\nTABLE_ID"),
        (node_keys[1], node_keys[4], "Column maps to\nCOLUMN_ID"),
        (node_keys[0], node_keys[5], "Joins on\nCENSUS_BLOCK_GROUP"),
        (node_keys[1], node_keys[5], "Joins on\nCENSUS_BLOCK_GROUP"),
        (node_keys[2], node_keys[5], "Joins on\nCENSUS_BLOCK_GROUP"),
        (node_keys[0], node_keys[6], "State/County\nFIPS segment"),
    ]

    for u, v, label in edges:
        g.add_edge(u, v, label=label)

    # Set up matplotlib figure
    plt.figure(figsize=(32, 22), dpi=150)
    plt.title(
        "SafeGraph Open Census Dataset Table Relationships, Schemas & Dependencies",
        fontsize=24,
        fontweight="bold",
        pad=40,
    )

    # Colors for each category
    colors = {"core": "#e3f2fd", "spatial": "#e8f5e9", "meta": "#fff3e0"}
    edgecolors = {"core": "#1565c0", "spatial": "#2e7d32", "meta": "#ef6c00"}

    # Use circular layout and scale it up to distribute nodes uniformly
    # and prevent overlap.
    pos = nx.circular_layout(g)
    pos = {
        node: (coords[0] * 12.5, coords[1] * 12.5)  # pyrefly: ignore
        for node, coords in pos.items()
    }

    # Draw node text labels with custom bboxes that automatically size to wrap the text
    for node, data in g.nodes(data=True):  # pyrefly: ignore
        cat = data["cat"]  # pyrefly: ignore
        x, y = pos[node]
        plt.text(
            x,
            y,
            node,
            fontsize=15.0,
            fontweight="semibold",
            fontfamily="monospace",
            horizontalalignment="center",
            verticalalignment="center",
            multialignment="left",
            bbox={
                "boxstyle": "round,pad=1.8",
                "fc": colors[cat],
                "ec": edgecolors[cat],
                "lw": 4,
            },
        )

    # Draw edges, adjusting margins to stop arrowheads nicely at the bbox borders
    nx.draw_networkx_edges(
        g,
        pos,
        edge_color="#78909c",
        width=4.5,
        arrowsize=45,
        arrowstyle="-|>",
        node_size=155000,  # Dictates the margin size for arrow clipping
    )

    # Draw edge labels
    edge_labels = {(u, v): d["label"] for u, v, d in g.edges(data=True)}
    nx.draw_networkx_edge_labels(
        g,
        pos,
        edge_labels=edge_labels,
        font_size=17,
        font_color="#37474f",
        label_pos=0.55,
        rotate=False,
    )

    # Adjust layout
    plt.axis("off")
    plt.tight_layout()

    # Save to file
    out_dir = Path("example_data")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "tables_relationships.png"
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    logger.info("Successfully saved relationship graph to %s", out_file)


if __name__ == "__main__":
    main()
