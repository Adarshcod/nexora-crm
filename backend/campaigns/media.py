from pathlib import Path

from rest_framework import serializers


MIB = 1024 * 1024
MEDIA_RULES = {
    "IMAGE": {
        "max_size": 5 * MIB,
        "types": {
            ".jpg": {"image/jpeg"},
            ".jpeg": {"image/jpeg"},
            ".png": {"image/png"},
        },
    },
    "VIDEO": {
        "max_size": 16 * MIB,
        "types": {
            ".mp4": {"video/mp4"},
            ".3gp": {"video/3gpp", "video/3gp"},
        },
    },
    "DOCUMENT": {
        "max_size": 100 * MIB,
        "types": {
            ".pdf": {"application/pdf"},
            ".txt": {"text/plain"},
            ".doc": {"application/msword"},
            ".docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
            ".xls": {"application/vnd.ms-excel"},
            ".xlsx": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
            ".ppt": {"application/vnd.ms-powerpoint"},
            ".pptx": {"application/vnd.openxmlformats-officedocument.presentationml.presentation"},
        },
    },
}


def validate_media_file(upload, media_type):
    rules = MEDIA_RULES.get(media_type)
    if not rules:
        raise serializers.ValidationError("Select image, video, or document media.")
    extension = Path(upload.name).suffix.lower()
    allowed_mimes = rules["types"].get(extension)
    content_type = str(getattr(upload, "content_type", "")).lower()
    if not allowed_mimes or content_type not in allowed_mimes | {"", "application/octet-stream"}:
        allowed = ", ".join(sorted(rules["types"]))
        raise serializers.ValidationError(
            f"Unsupported {media_type.lower()} file. Allowed extensions: {allowed}."
        )
    if upload.size <= 0 or upload.size > rules["max_size"]:
        limit = rules["max_size"] // MIB
        raise serializers.ValidationError(f"File must be non-empty and no larger than {limit} MB.")
    return upload


def canonical_content_type(filename, media_type):
    rules = MEDIA_RULES.get(media_type, {})
    allowed = rules.get("types", {}).get(Path(filename).suffix.lower(), set())
    return sorted(allowed)[0] if allowed else "application/octet-stream"
