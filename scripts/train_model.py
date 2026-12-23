import argparse
from pathlib import Path

from ml.data import DATA_DIR, load_dti_data
from ml.features import CROSSED
from ml.serialization import DEFAULT_MODEL_DIR, export_model
from ml.training import fit_selected


def main() -> None:
    parser = argparse.ArgumentParser(description="Fit the selected logreg model on all pairs.")
    parser.add_argument("--dataset-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR)
    args = parser.parse_args()

    _, _, pairs = load_dti_data(args.dataset_dir)
    model = fit_selected(pairs)
    metadata = export_model(
        model,
        args.model_dir,
        feature_set=CROSSED,
        n_pairs=len(pairs),
        training_origin="fixed_hyperparameters",
    )
    print(
        f"{metadata.model_version} ({metadata.training_origin}): "
        f"{metadata.n_pairs:,} pairs, C={metadata.c:g}, "
        f"threshold={metadata.threshold:g} → {args.model_dir.resolve()}"
    )


if __name__ == "__main__":
    main()
