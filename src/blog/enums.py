from enum import StrEnum


class Relation(StrEnum):
    CATEGORY = "category"
    AUTHOR = "author"


class ImageFormat(StrEnum):
    JPEG = "JPEG"
    PNG = "PNG"
    WEBP = "WEBP"


MAX_COVER_BYTES = 5 * 1024 * 1024
