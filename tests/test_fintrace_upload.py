"""FINTRACE PDF/CSV upload: extraction, endpoint, honest failures."""

import json
import threading
import unittest
import urllib.error
import urllib.request
import zlib

from fintrace.pdf import extract_pdf_text, from_upload, rows_from_text
from server import handle_upload, make_server

LINES = [
    "Account statement December 2026",
    "2026-12-26 Invoice to Acme 10,000.00 25,000.00",
    "2026-12-26 Invoice to Acme 10,000.00 35,000.00",
    "2026-12-28 Salary from Employer 3,000.00 38,000.00",
    "2026-12-29 Rent to landlord -1,200.00 36,800.00",
    "2026-12-30 Software subscription -49.00 36,751.00",
]


def make_pdf(lines, compress=True):
    """Minimal valid one-page PDF with a real text layer."""
    def esc(text):
        return text.replace("\\", "\\\\").replace("(", "\\(") \
                   .replace(")", "\\)")
    content = ["BT /F1 11 Tf 50 800 Td"]
    for i, line in enumerate(lines):
        if i:
            content.append("0 -16 Td")
        content.append(f"({esc(line)}) Tj")
    content.append("ET")
    stream = "\n".join(content).encode()
    if compress:
        stream = zlib.compress(stream)
        filt = " /Filter /FlateDecode"
    else:
        filt = ""
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + filt.encode()
        + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n").encode()
    return bytes(out)


class TestPdfExtraction(unittest.TestCase):
    def test_compressed_and_plain_text_layer(self):
        for compress in (True, False):
            text = extract_pdf_text(make_pdf(LINES, compress))
            self.assertIn("Invoice to Acme", text)
            self.assertEqual(len(text.splitlines()), len(LINES))

    def test_rows_balance_column_and_citations(self):
        rows = rows_from_text("\n".join(LINES))
        self.assertEqual(len(rows), 5)
        # Second amount is the running balance, not the transaction.
        self.assertEqual(rows[0]["amount"], 10000.0)
        self.assertEqual(rows[-1]["amount"], -49.0)

    def test_pdf_upload_full_analysis(self):
        result = handle_upload("statement.pdf", make_pdf(LINES),
                               threshold=10000, expected=21751)
        self.assertEqual(result["kind"], "pdf")
        self.assertEqual(result["rows"], 5)
        self.assertTrue(result["reconcile"]["reconciled"])
        duplicates = [a for a in result["anomalies"]
                      if "duplicate" in a["flags"]]
        self.assertEqual(len(duplicates), 2)
        self.assertTrue(duplicates[0]["citation"].startswith("PDF line"))

    def test_csv_upload(self):
        csv = (b"date,description,amount,entity\n"
               b"2026-12-28,Salary,3000,Employer\n")
        trace, kind = from_upload("ledger.csv", csv)
        self.assertEqual(kind, "csv")
        self.assertEqual(trace.rows[0]["amount"], 3000.0)

    def test_scanned_pdf_and_bad_files_fail_honestly(self):
        with self.assertRaisesRegex(ValueError, "no text layer"):
            handle_upload("scan.pdf", make_pdf([]))
        with self.assertRaisesRegex(ValueError, "not a PDF"):
            handle_upload("fake.pdf", b"hello")
        with self.assertRaisesRegex(ValueError, "unsupported file"):
            handle_upload("ledger.xlsx", b"whatever")
        with self.assertRaisesRegex(ValueError, "empty"):
            handle_upload("ledger.csv", b"")

    def test_european_amounts_and_dates(self):
        rows = rows_from_text(
            "26.12.2026 Rechnung an Acme 10.000,00\n"
            "29.12.2026 Miete landlord -1.200,00")
        self.assertEqual([r["amount"] for r in rows],
                         [10000.0, -1200.0])


class TestUploadEndpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(port=0)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def upload(self, filename, data, query="threshold=10000&expected=21751"):
        request = urllib.request.Request(
            f"{self.base}/api/fintrace/upload?filename={filename}&{query}",
            data=data, method="POST",
            headers={"Content-Type": "application/octet-stream"})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def test_pdf_and_csv_over_http(self):
        status, data = self.upload("statement.pdf", make_pdf(LINES))
        self.assertEqual(status, 200)
        self.assertEqual(data["rows"], 5)
        status, data = self.upload(
            "ledger.csv",
            b"date,description,amount\n2026-12-28,Salary,21751\n")
        self.assertEqual(status, 200)
        self.assertTrue(data["reconcile"]["reconciled"])

    def test_bad_upload_is_400(self):
        status, data = self.upload("scan.pdf", make_pdf([]))
        self.assertEqual(status, 400)
        self.assertIn("no text layer", data["error"])
        status, _ = self.upload("x.pdf", b"nope", query="threshold=abc")
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
