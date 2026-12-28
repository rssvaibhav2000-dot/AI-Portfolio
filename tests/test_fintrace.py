import unittest

from fintrace.engine import FinTrace, parse_amount, parse_date

SAMPLE = (
    "date,description,amount,entity\n"
    "2026-12-26,Invoice to Acme,10000,Acme\n"
    "2026-12-26,Invoice to Acme,10000,Acme\n"
    "2026-12-28,Salary,3000,Employer\n"
)


class TestParseAmount(unittest.TestCase):
    def test_plain_and_currency(self):
        self.assertEqual(parse_amount("100"), 100.0)
        self.assertEqual(parse_amount("€100"), 100.0)
        self.assertEqual(parse_amount("$1,000.50"), 1000.50)
        self.assertEqual(parse_amount("-250.25"), -250.25)

    def test_european_formats(self):
        self.assertEqual(parse_amount("1.000,50"), 1000.50)
        self.assertEqual(parse_amount("12,50"), 12.50)
        self.assertEqual(parse_amount("1.000.000"), 1000000.0)
        self.assertEqual(parse_amount("1,000,000"), 1000000.0)

    def test_accounting_negative(self):
        self.assertEqual(parse_amount("(1,000)"), -1000.0)

    def test_rejects_garbage_and_non_finite(self):
        for bad in ("", None, "abc", "nan", "inf", "-inf", "1.2.3", "€"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                parse_amount(bad)


class TestParseDate(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(parse_date("2026-12-28").isoformat(), "2026-12-28")
        self.assertEqual(parse_date("28/12/2026").isoformat(), "2026-12-28")
        self.assertEqual(parse_date("28.12.2026").isoformat(), "2026-12-28")
        self.assertIsNone(parse_date("not a date"))
        self.assertIsNone(parse_date(""))


class TestFromCsv(unittest.TestCase):
    def test_sample_rows_and_citations(self):
        trace = FinTrace.from_csv(SAMPLE)
        self.assertEqual(len(trace.rows), 3)
        self.assertEqual(trace.rows[0]["line"], 2)

    def test_capitalised_headers_and_bom(self):
        trace = FinTrace.from_csv(
            "\ufeffDate,Description,Amount\n2026-01-05,Salary,3000\n")
        self.assertEqual(trace.rows[0]["amount"], 3000.0)
        self.assertEqual(trace.rows[0]["description"], "Salary")

    def test_blank_lines_skipped(self):
        trace = FinTrace.from_csv(
            "date,description,amount\n2026-01-05,X,10\n\n2026-01-06,Y,20\n")
        self.assertEqual(len(trace.rows), 2)

    def test_missing_amount_column_is_an_error(self):
        with self.assertRaises(ValueError):
            FinTrace.from_csv("date,description\n2026-01-05,X\n")

    def test_bad_amount_reports_line(self):
        with self.assertRaises(ValueError) as ctx:
            FinTrace.from_csv(
                "date,description,amount\n2026-01-05,X,lots\n")
        self.assertIn("line 2", str(ctx.exception))

    def test_citation_uses_physical_line_with_embedded_newline(self):
        trace = FinTrace.from_csv(
            'date,description,amount\n'
            '2026-01-05,"Fee, monthly\nsecond line",10000\n'
            '2026-01-06,Salary,3000\n')
        self.assertEqual([row["line"] for row in trace.rows], [2, 4])

    def test_entity_extracted_from_description(self):
        trace = FinTrace.from_csv(
            "date,description,amount\n2026-01-05,Payment to Acme GmbH,10\n")
        self.assertIn("Acme", trace.rows[0]["entity"])


class TestChecks(unittest.TestCase):
    def test_anomaly_flags(self):
        anomalies = FinTrace.from_csv(SAMPLE).anomalies()
        by_line = {a["line"]: a["flags"] for a in anomalies}
        # 2026-12-26 is a Saturday; duplicated, large and round.
        for flag in ("duplicate", "large_amount", "round_amount", "weekend"):
            self.assertIn(flag, by_line[2])
            self.assertIn(flag, by_line[3])
        self.assertIn("round_amount", by_line[4])
        self.assertNotIn("weekend", by_line[4])  # Monday

    def test_bad_date_flagged_not_crashed(self):
        trace = FinTrace.from_csv(
            "date,description,amount\nyesterday,X,10\n")
        self.assertIn("bad_date", trace.anomalies()[0]["flags"])

    def test_threshold_validation(self):
        trace = FinTrace.from_csv(SAMPLE)
        with self.assertRaises(ValueError):
            trace.anomalies(threshold=-1)

    def test_categorize(self):
        trace = FinTrace.from_csv(
            "date,description,amount\n"
            "2026-01-05,Monthly salary,3000\n"
            "2026-01-06,Office rent,900\n"
            "2026-01-07,Mystery,10\n")
        categories = [row["category"] for row in trace.categorize()]
        self.assertEqual(categories, ["income", "housing", "other"])

    def test_benford_observed_sums_to_one(self):
        trace = FinTrace.from_csv(SAMPLE)
        benford = trace.benford()
        self.assertAlmostEqual(
            sum(v["observed"] for v in benford.values()), 1.0, places=2)
        self.assertEqual(benford["1"]["expected"], 0.301)
        self.assertEqual(benford["1"]["observed"], round(2 / 3, 3))

    def test_benford_small_amounts(self):
        trace = FinTrace.from_csv(
            "date,description,amount\n2026-01-05,X,0.05\n2026-01-06,Y,0\n")
        self.assertEqual(trace.benford()["5"]["observed"], 1.0)

    def test_entities_and_reconcile(self):
        trace = FinTrace.from_csv(SAMPLE)
        self.assertEqual(trace.entities()["Acme"],
                         {"total": 20000.0, "count": 2})
        self.assertTrue(trace.reconcile(23000)["reconciled"])
        result = trace.reconcile(20000)
        self.assertFalse(result["reconciled"])
        self.assertEqual(result["difference"], 3000.0)
        with self.assertRaises(ValueError):
            trace.reconcile(float("nan"))

    def test_evidence_bundle_and_report(self):
        trace = FinTrace.from_csv(SAMPLE)
        bundle = trace.evidence_bundle()
        self.assertEqual(len(bundle["timeline"]), 3)
        self.assertTrue(bundle["anomalies"])
        report = trace.report_md()
        self.assertIn("# FINTRACE evidence report", report)
        self.assertIn("CSV line 2", report)

    def test_report_escapes_markdown_pipes(self):
        trace = FinTrace.from_csv(
            "date,description,amount\n2026-12-26,Fee | charge,10000\n")
        self.assertIn("Fee \\| charge", trace.report_md())

    def test_empty_ledger(self):
        trace = FinTrace.from_csv("date,description,amount\n")
        self.assertEqual(trace.anomalies(), [])
        self.assertTrue(trace.reconcile(0)["reconciled"])
        self.assertIn("Rows: 0", trace.report_md())


if __name__ == "__main__":
    unittest.main()
