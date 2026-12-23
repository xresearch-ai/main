from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies.prediction import ModelInfoDep, PredictionServiceDep
from app.api.middleware.metrics import app_metrics
from app.schemas.common import ErrorResponse
from app.schemas.prediction import (
    ForwardRequest,
    ForwardResponse,
    ModelResponse,
    ModelsResponse,
)
from app.services.contracts import UnknownCatalogId
from app.services.prediction import ModelUnavailable

router = APIRouter(tags=["Prediction"])


@router.post(
    "/forward",
    summary="Получить предсказание для пары из каталогов",
    description="Молекула и мишень ищутся в своих каталогах независимо. "
    "Успешный ответ возвращается после сохранения предсказания.",
    responses={
        404: {
            "model": ErrorResponse,
            "description": "ID молекулы или мишени отсутствует в каталоге",
        },
        503: {"model": ErrorResponse, "description": "Модель, каталог или хранилище недоступны"},
    },
)
@app_metrics
def forward(body: ForwardRequest, service: PredictionServiceDep) -> ForwardResponse:
    try:
        record = service.forward(body.compound_id, body.target_id)
    except UnknownCatalogId as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except ModelUnavailable as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Model is unavailable") from error
    except SQLAlchemyError as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Prediction storage is unavailable"
        ) from error

    return ForwardResponse(
        prediction_id=record.prediction_id,
        compound_id=record.compound_id,
        target_id=record.target_id,
        model_version=record.prediction.model_version,
        score=record.prediction.score,
        predicted_label=record.prediction.predicted_label,
        threshold=record.prediction.threshold,
        created_at=record.created_at,
    )


@router.get(
    "/models",
    summary="Получить метаданные активной модели",
    responses={503: {"model": ErrorResponse, "description": "Модель недоступна"}},
)
@app_metrics
def models(info: ModelInfoDep) -> ModelsResponse:
    return ModelsResponse(items=[ModelResponse.model_validate(info)])
