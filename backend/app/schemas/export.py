"""Schemas for export responses."""

from pydantic import BaseModel


class ExportMissingResponse(BaseModel):
    """Placeholder — actual response is a streaming CSV file."""

    pass


class ExportExtraResponse(BaseModel):
    """Placeholder — actual response is a streaming ZIP file."""

    pass
