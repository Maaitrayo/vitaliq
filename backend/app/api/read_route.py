from fastapi import Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy.exc import SQLAlchemyError


class PrivateReadRoute(APIRoute):
    unavailable_detail = "Data unavailable"

    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                response = await handler(request)
            except RequestValidationError as error:
                response = JSONResponse(status_code=422, content={"detail": [
                    {key: item[key] for key in ("loc", "msg", "type")}
                    for item in error.errors()
                ]})
            except SQLAlchemyError:
                response = JSONResponse(status_code=503, content={"detail": self.unavailable_detail})
            response.headers["Cache-Control"] = "no-store"
            return response

        return handle
