from pathlib import Path
from typing import Literal

import pandas as pd

from ml.features import COMPOUND_FEATURES, PAIR_IDS, PROTEIN_FEATURES

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "dataset"
type DatasetFile = Literal["compounds.parquet", "proteins.parquet", "compound_protein.parquet"]
DATA_FILES: tuple[DatasetFile, DatasetFile, DatasetFile] = (
    "compounds.parquet",
    "proteins.parquet",
    "compound_protein.parquet",
)


def load_dti_data(data_dir: Path = DATA_DIR) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    compounds_path, proteins_path, links_path = (data_dir / name for name in DATA_FILES)
    missing = [name for name in DATA_FILES if not (data_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"В {data_dir} отсутствуют {', '.join(missing)}. Выполните ноутбук 01-data.ipynb."
        )

    compounds = pd.read_parquet(compounds_path, columns=["id", *COMPOUND_FEATURES])
    proteins = pd.read_parquet(proteins_path, columns=["id", *PROTEIN_FEATURES])
    links = pd.read_parquet(links_path, columns=[*PAIR_IDS, "label"])
    for path, catalog in [(compounds_path, compounds), (proteins_path, proteins)]:
        if catalog["id"].isna().any() or not catalog["id"].is_unique:
            raise ValueError(f"{path.name}: идентификаторы должны быть заполнены и уникальны.")

    if links[PAIR_IDS].isna().any().any() or links.duplicated(PAIR_IDS).any():
        raise ValueError("Каждая пара должна иметь два идентификатора и встречаться один раз.")
    if not links["label"].isin([0, 1]).all() or links["label"].nunique() != 2:
        raise ValueError("В таблице пар ожидаются оба класса (0 и 1) без пропусков.")

    pairs = links.merge(
        compounds.rename(columns={"id": "compound_id"}),
        how="inner",
        on="compound_id",
        validate="many_to_one",
    ).merge(
        proteins.rename(columns={"id": "target_id"}),
        how="inner",
        on="target_id",
        validate="many_to_one",
    )
    if len(pairs) != len(links):
        raise ValueError("Некоторым размеченным парам не соответствуют молекулы или белки.")
    pairs["label"] = pairs["label"].astype(int)
    return compounds, proteins, pairs.sort_values(PAIR_IDS, ignore_index=True)
