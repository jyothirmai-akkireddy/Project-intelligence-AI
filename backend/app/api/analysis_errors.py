from fastapi import HTTPException

from app.llm.client import (LLMRequestError, ModelOutputError, ProviderAccessError,
                            ProviderInputError, ProviderRateLimit, ProviderTimeout)
from app.rag.embeddings import EmbeddingError


def analysis_service_error(exc: LLMRequestError | EmbeddingError) -> HTTPException:
    headers = {}
    if isinstance(exc, ProviderRateLimit):
        if exc.seconds is not None:
            headers["Retry-After"] = str(exc.seconds)
        return HTTPException(429, "Analysis paused. The AI provider reached its rate limit.", headers=headers)
    if isinstance(exc, ModelOutputError):
        return HTTPException(502, "Groq could not generate a valid project report. Retry analysis to try again.")
    if isinstance(exc, ProviderAccessError):
        return HTTPException(503, "Groq rejected access. Check the backend API key and model permissions.")
    if isinstance(exc, ProviderInputError):
        return HTTPException(422, "The selected project evidence exceeds the analysis input limit.")
    if isinstance(exc, ProviderTimeout):
        return HTTPException(504, "Groq took too long to respond. Retry analysis.")
    message = "Could not prepare document embeddings." if isinstance(exc, EmbeddingError) else "The AI provider could not complete this request."
    return HTTPException(503, message, headers=headers)
