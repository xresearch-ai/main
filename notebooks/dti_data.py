from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "dataset"

PAIR_IDS = ["compound_id", "target_id"]
COMPOUND_FEATURES = [
    "molecular_weight",
    "logp",
    "tpsa",
    "h_bond_donors",
    "h_bond_acceptors",
    "rotatable_bonds",
    "aromatic_rings",
]
PROTEIN_FEATURES = ["n_go_functions", "n_go_processes", "n_pathways"]
NUMERIC_FEATURES = COMPOUND_FEATURES + PROTEIN_FEATURES


def load_dti_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    compounds = pd.read_parquet(DATA_DIR / "compounds.parquet", columns=["id", *COMPOUND_FEATURES])
    proteins = pd.read_parquet(DATA_DIR / "proteins.parquet", columns=["id", *PROTEIN_FEATURES])
    links = pd.read_parquet(DATA_DIR / "compound_protein.parquet", columns=[*PAIR_IDS, "label"])

    pairs = links.merge(
        compounds.rename(columns={"id": "compound_id"}),
        on="compound_id",
        validate="many_to_one",
    ).merge(
        proteins.rename(columns={"id": "target_id"}),
        on="target_id",
        validate="many_to_one",
    )
    return compounds, proteins, pairs
