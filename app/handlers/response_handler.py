from typing import Any
from fastapi.responses import JSONResponse


def success(status: bool = True, message: str = "Success", data: Any = None, status_code: int = 200):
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


def error(status: bool = False, message: str = "An error occurred", data: Any = None, status_code: int = 400):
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