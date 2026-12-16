from datetime import datetime

from fastapi import APIRouter, HTTPException, Request
from pixel_data.dashboard.studio import Invalid
from starlette.concurrency import run_in_threadpool

from pixel_server.animate.upload import TooBig, read_capped
from pixel_server.pixelize.pictures import PICTURE_LIMIT, TYPES, picture_list, save_picture
from pixel_server.pixelize.pixelize_form import pixelize_options, read_form
from pixel_server.pixelize.pixelized import make_pixelized, pixelized_list

router = APIRouter()


@router.get("/api/pixelize/options")
def options() -> dict:
    return pixelize_options()


@router.get("/api/pixelize/pictures")
def pictures(request: Request) -> dict:
    return picture_list(request.app.state.layout.data)


# The picture is the whole body, as for Animate's uploads: multipart needs a package this project lacks.
@router.post("/api/pixelize/pictures")
async def add_picture(request: Request, name: str = "picture.png") -> dict:
    if request.headers.get("content-type", "").split(";")[0].strip() not in TYPES:
        raise HTTPException(415, "Add a PNG, JPEG or WebP.")

    if int(request.headers.get("content-length") or 0) > PICTURE_LIMIT:
        raise HTTPException(413, f"Too big: add at most {PICTURE_LIMIT // 1_000_000} MB.")

    try:
        body = await read_capped(request.stream(), PICTURE_LIMIT)
        saved = await run_in_threadpool(save_picture, request.app.state.layout.data, name, body, datetime.now())
    except TooBig as error:
        raise HTTPException(413, str(error)) from error
    except Invalid as error:
        raise HTTPException(400, str(error)) from error

    return {"picture": saved}


@router.get("/api/pixelized")
def pixelized(request: Request) -> dict:
    return pixelized_list(request.app.state.layout.data)


# A plain def, so FastAPI runs it on a worker thread: a big picture takes a second or two.
@router.post("/api/pixelize")
def pixelize(request: Request, body: dict) -> dict:
    data = request.app.state.layout.data

    try:
        picture, settings = read_form(data, body)
    except Invalid as error:
        raise HTTPException(400, str(error)) from error

    return {"pixelized": make_pixelized(data, picture, settings, datetime.now())}
