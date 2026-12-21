import logging
from dataclasses import asdict, fields
from math import isfinite
from pathlib import Path

import numpy as np
import pandas as pd

from app.services.contracts import Label, ModelInfo, PairFeatures, Prediction
from app.services.prediction import ModelUnavailable
from ml.serialization import load_model

logger = logging.getLogger(__name__)


class SklearnPredictor:
    def __init__(self, directory: Path) -> None:
        self._pipeline, metadata = load_model(directory)
        feature_names = {field.name for field in fields(PairFeatures)}
        if not feature_names.issuperset(metadata.input_features):
            raise ValueError("Model input features are incompatible with PairFeatures.")

        self._positive_class_index = tuple(self._pipeline.classes_).index(1)
        self._info = ModelInfo(
            model_version=metadata.model_version,
            model_type=metadata.model_type,
            input_features=metadata.input_features,
            threshold=metadata.threshold,
        )

    def get_model_info(self) -> ModelInfo:
        return self._info

    def predict(self, features: PairFeatures) -> Prediction:
        values = asdict(features)
        inputs = [values[name] for name in self._info.input_features]
        try:
            frame = pd.DataFrame(
                [[np.nan if value is None else value for value in inputs]],
                columns=self._info.input_features,
                dtype=np.float64,
            )
            score = float(self._pipeline.predict_proba(frame)[0, self._positive_class_index])
            raw_label = self._pipeline.predict(frame).item()
            if not isfinite(score) or not 0 <= score <= 1 or raw_label not in (0, 1):
                raise ValueError("Pipeline returned an invalid score or label.")
        except Exception as error:
            logger.warning("Model inference failed (%s)", type(error).__name__)
            raise ModelUnavailable from error

        label: Label = 1 if raw_label == 1 else 0
        return Prediction(
            score=score,
            predicted_label=label,
            model_version=self._info.model_version,
            threshold=self._info.threshold,
        )
