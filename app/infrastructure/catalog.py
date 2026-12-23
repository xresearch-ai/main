import math
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

import pyarrow.parquet as pq

from app.schemas.catalog import Compound, Target
from app.services.contracts import PairFeatures, UnknownCatalogId
from ml.features import COMPOUND_FEATURES, PROTEIN_FEATURES

type Measurements = tuple[float | None, ...]


def _measurement(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError("Non-numeric feature")
    if math.isnan(value):
        return None
    if not math.isfinite(value):
        raise ValueError("Infinite feature")
    return float(value)


def _rows(
    path: Path, metadata: list[str], features: list[str]
) -> Iterator[tuple[str, dict[str, str | None], Measurements]]:
    columns = ["id", *metadata, *features]
    with pq.ParquetFile(path) as source:
        if not set(columns).issubset(source.schema_arrow.names):
            raise ValueError("Missing catalog columns")
        table = source.read(columns=columns)
    if not table.num_rows:
        raise ValueError("Empty catalog")

    seen: set[str] = set()
    # Arrow converts nullable columns to native Python values, including None for nulls.
    for row in table.sort_by("id").to_pylist():
        key = row["id"]
        if (
            not isinstance(key, str)
            or not key.strip()
            or len(key) > 128
            or "\x00" in key
            or key in seen
        ):
            raise ValueError("Invalid or duplicate catalog ID")
        seen.add(key)
        fields = {}
        for column in metadata:
            value = row[column]
            fields[column] = None if isinstance(value, float) and math.isnan(value) else value
        yield key, fields, tuple(_measurement(row[name]) for name in features)


@dataclass(frozen=True, slots=True)
class ParquetCatalog:
    compounds: tuple[Compound, ...]
    targets: tuple[Target, ...]
    _compound_features: Mapping[str, Measurements]
    _target_features: Mapping[str, Measurements]

    @classmethod
    def load(cls, dataset_dir: Path) -> "ParquetCatalog":
        compounds = []
        compound_features = {}
        for key, fields, values in _rows(
            dataset_dir / "compounds.parquet",
            ["name", "canonicalSmiles", "drugType"],
            COMPOUND_FEATURES,
        ):
            compounds.append(
                Compound(
                    id=key,
                    name=fields["name"],
                    canonical_smiles=fields["canonicalSmiles"],
                    drug_type=fields["drugType"],
                )
            )
            compound_features[key] = values
        targets = []
        target_features = {}
        for key, fields, values in _rows(
            dataset_dir / "proteins.parquet",
            ["approvedSymbol", "approvedName", "biotype"],
            PROTEIN_FEATURES,
        ):
            targets.append(
                Target(
                    id=key,
                    symbol=fields["approvedSymbol"],
                    name=fields["approvedName"],
                    biotype=fields["biotype"],
                )
            )
            target_features[key] = values
        return cls(
            tuple(compounds),
            tuple(targets),
            MappingProxyType(compound_features),
            MappingProxyType(target_features),
        )

    def get_features(self, compound_id: str, target_id: str) -> PairFeatures:
        compound = self._compound_features.get(compound_id)
        if compound is None:
            raise UnknownCatalogId("compound_id", compound_id)
        target = self._target_features.get(target_id)
        if target is None:
            raise UnknownCatalogId("target_id", target_id)
        return PairFeatures(*compound, *target)
