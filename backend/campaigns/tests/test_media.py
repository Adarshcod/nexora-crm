from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from rest_framework.serializers import ValidationError

from campaigns.media import canonical_content_type, validate_media_file


class MediaValidationTests(SimpleTestCase):
    def test_accepts_supported_image(self):
        upload = SimpleUploadedFile("robot.png", b"png", content_type="image/png")
        self.assertIs(validate_media_file(upload, "IMAGE"), upload)

    def test_rejects_media_type_mismatch(self):
        upload = SimpleUploadedFile("robot.pdf", b"pdf", content_type="application/pdf")
        with self.assertRaises(ValidationError):
            validate_media_file(upload, "IMAGE")

    def test_uses_canonical_mime_for_meta(self):
        self.assertEqual(canonical_content_type("guide.pdf", "DOCUMENT"), "application/pdf")
