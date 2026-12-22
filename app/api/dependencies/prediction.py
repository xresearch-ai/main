from collections.abc import Callable
from typing import Annotated, Protocol, cast

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies.common import DBSessionDep
from app.services.contracts import (
    FeatureCatalog,
    ModelInfo,
    ModelMetadataProvider,
    PredictionWriter,
    Predictor,
)
from app.services.prediction import PredictionService


class LoadedPredictor(Predictor, ModelMetadataProvider, Protocol):
    """The shared predictor exposed through application state."""


def get_predictor(request: Request) -> LoadedPredictor:
    predictor = cast(LoadedPredictor | None, request.app.state.predictor)
    if predictor is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Model is unavailable")
    return predictor


PredictorDep = Annotated[LoadedPredictor, Depends(get_predictor)]


def get_model_info(predictor: PredictorDep) -> ModelInfo:
    info = predictor.get_model_info()
    if info is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Model is unavailable")
    return info


def get_feature_catalog(request: Request) -> FeatureCatalog:
    catalog = cast(FeatureCatalog | None, getattr(request.app.state, "feature_catalog", None))
    if catalog is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Feature catalog is unavailable")
    return catalog


def get_prediction_writer(request: Request, session: DBSessionDep) -> PredictionWriter:
    factory = cast(
        Callable[[Session], PredictionWriter] | None,
        getattr(request.app.state, "prediction_writer_factory", None),
    )
    if factory is None:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Prediction storage is unavailable"
        )
    try:
        return factory(session)
    except SQLAlchemyError as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Prediction storage is unavailable"
        ) from error


ModelInfoDep = Annotated[ModelInfo, Depends(get_model_info)]
FeatureCatalogDep = Annotated[FeatureCatalog, Depends(get_feature_catalog)]
PredictionWriterDep = Annotated[PredictionWriter, Depends(get_prediction_writer)]


def get_prediction_service(
    predictor: PredictorDep,
    _model_info: ModelInfoDep,
    catalog: FeatureCatalogDep,
    writer: PredictionWriterDep,
) -> PredictionService:
    return PredictionService(catalog, predictor, writer)


PredictionServiceDep = Annotated[PredictionService, Depends(get_prediction_service)]
