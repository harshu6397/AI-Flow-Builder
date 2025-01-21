from typing import Any
from fastapi.responses import JSONResponse
from fastapi import status
from app.constants import (
    REQUEST_SUCCESSFUL,
    INTERNAL_SERVER_ERROR,
    BAD_REQUEST
)


def success(status: bool = True, message: str = REQUEST_SUCCESSFUL, data: Any = None, status_code: int = status.HTTP_200_OK):
    """Generate success response"""
    try:
        return JSONResponse(
            status_code=status_code,
            content={
                "status": status,
                "message": message,
                "data": data
            }
        )
    except Exception as e:
        return {
            "status": status,
            "message": message,
            "data": data
        }


def error(status: bool = False, message: str = BAD_REQUEST, data: Any = None, status_code: int = status.HTTP_400_BAD_REQUEST):
    """Generate error response"""
    try:
        return JSONResponse(
            status_code=status_code,
            content={
                "status": status,
                "message": message,
                "data": data
            }
        )
    except Exception as e:
        return {
            "status": status,
            "message": message,
            "data": data
        } 