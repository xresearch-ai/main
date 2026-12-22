from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.infrastructure.catalog import ParquetCatalog
from app.main import create_app
from app.services.contracts import FeatureCatalog, PairFeatures, UnknownCatalogId
from ml.features import COMPOUND_FEATURES, PROTEIN_FEATURES


@pytest.fixture
def dataset(tmp_path: Path) -> Path:
    pq.write_table(
        pa.table(
            {
                "id": ["C2", "C1"],
                "name": [None, "Drug[42]"],
                "canonicalSmiles": [None, "NC"],
                "drugType": [None, "Small molecule"],
                **{name: [None, float(i)] for i, name in enumerate(COMPOUND_FEATURES)},
            }
        ),
        tmp_path / "compounds.parquet",
    )
    pq.write_table(
        pa.table(
            {
                "id": ["T2", "T1"],
                "approvedSymbol": ["AbC", None],
                "approvedName": ["Protein", None],
                "biotype": ["coding", None],
                **{name: [i, float("nan")] for i, name in enumerate(PROTEIN_FEATURES, 7)},
            }
        ),
        tmp_path / "proteins.parquet",
    )
    return tmp_path


def test_independent_lookup_and_missing_measurements(dataset: Path) -> None:
    catalog: FeatureCatalog = ParquetCatalog.load(dataset)
    assert catalog.get_features("C1", "T2") == PairFeatures(0, 1, 2, 3, 4, 5, 6, 7, 8, 9)
    assert catalog.get_features("C2", "T1") == PairFeatures(*(None,) * 10)
    for compound, target, field in [("X", "T1", "compound_id"), ("C1", "X", "target_id")]:
        with pytest.raises(UnknownCatalogId) as exc:
            catalog.get_features(compound, target)
        assert (exc.value.field, exc.value.value) == (field, "X")


def test_catalog_search_and_lifetime(dataset: Path) -> None:
    app = create_app(Settings(dataset_dir=dataset, model_dir=dataset / "model"))
    with TestClient(app) as client:
        app.state.session_factory = None
        (dataset / "compounds.parquet").unlink()
        (dataset / "proteins.parquet").unlink()
        assert client.get("/compounds", params={"q": "uG["}).json() == {
            "items": [
                {
                    "id": "C1",
                    "name": "Drug[42]",
                    "canonical_smiles": "NC",
                    "drug_type": "Small molecule",
                }
            ],
            "total": 1,
            "limit": 20,
            "offset": 0,
        }
        for term in ("abc", "Tein", "t2"):
            assert client.get("/targets", params={"q": term}).json()["items"] == [
                {"id": "T2", "symbol": "AbC", "name": "Protein", "biotype": "coding"}
            ]
        for path, key in [("/compounds", "C2"), ("/targets", "T2")]:
            page = client.get(path, params={"limit": 1, "offset": 1}).json()
            assert page["total"] == 2 and len(page["items"]) == 1
            assert page["items"][0]["id"] == key
            assert client.get(path, params={"q": ".*"}).json()["items"] == []
            for invalid in ({"limit": 101}, {"offset": -1}, {"q": "x" * 129}):
                assert client.get(path, params=invalid).status_code == 422
        assert client.get("/compounds?q=c2").json()["items"][0]["name"] is None
        assert client.get("/targets?limit=1").json()["items"][0]["symbol"] is None
    assert app.state.feature_catalog is None


@pytest.mark.parametrize("defect", ["duplicate", "blank", "infinity", "column", "file"])
def test_failed_load_disables_both_catalogs(dataset: Path, defect: str) -> None:
    path = dataset / "proteins.parquet"
    table = pq.read_table(path)
    if defect == "file":
        path.unlink()
    else:
        if defect == "column":
            table = table.drop(["n_pathways"])
        elif defect == "infinity":
            table = table.set_column(4, "n_go_functions", pa.array([0, float("inf")]))
        else:
            ids = ["T1", "T1" if defect == "duplicate" else " "]
            table = table.set_column(0, "id", pa.array(ids))
        pq.write_table(table, path)
    app = create_app(Settings(dataset_dir=dataset, model_dir=dataset / "model"))
    with TestClient(app) as client:
        app.state.session_factory = None
        assert app.state.feature_catalog is None
        for path_name in ("/compounds", "/targets"):
            assert client.get(path_name).status_code == 503
