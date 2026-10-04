import pandas as pd
from django.test import SimpleTestCase

from leads.tasks import is_remark_column, map_columns, normalise_column_name


class ImportColumnMappingTests(SimpleTestCase):
    def test_normalises_punctuation_spacing_and_camel_case(self):
        self.assertEqual(
            normalise_column_name("  Sales Rep's___LatestRemarks-2026 "),
            "sales rep s latest remarks 2026",
        )

    def test_maps_existing_remark_aliases(self):
        for header in ("Remark", "REMARKS", "Notes", "Follow-up Remark"):
            with self.subTest(header=header):
                mapped = map_columns(
                    pd.DataFrame(columns=["Student Name", "Mobile", header])
                )
                self.assertEqual(mapped["notes"], header)

    def test_maps_descriptive_remark_headers(self):
        headers = (
            "Sales Rep Latest Remarks 2026",
            "Admission Feedback",
            "LeadRemarks",
            "Last Call Outcome",
            "Next Action",
            "CRM Disposition",
        )
        for header in headers:
            with self.subTest(header=header):
                self.assertTrue(is_remark_column(header))
                mapped = map_columns(
                    pd.DataFrame(columns=["Full Name", "Phone Number", header])
                )
                self.assertEqual(mapped["notes"], header)

    def test_does_not_treat_unrelated_free_text_headers_as_remarks(self):
        for header in ("Course Description", "School Name", "Lead Status"):
            with self.subTest(header=header):
                self.assertFalse(is_remark_column(header))
                mapped = map_columns(
                    pd.DataFrame(columns=["Name", "Phone", header])
                )
                self.assertNotIn("notes", mapped)

    def test_exact_remark_alias_takes_priority_over_semantic_match(self):
        mapped = map_columns(
            pd.DataFrame(
                columns=["Name", "Phone", "Call Outcome", "Remarks"]
            )
        )
        self.assertEqual(mapped["notes"], "Remarks")
