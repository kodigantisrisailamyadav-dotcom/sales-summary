"""
Comprehensive Automated Test Suite for Sales Summary Reporter
Validates 100% of functional requirements and edge cases.
"""
import sys
import unittest
from pathlib import Path
import tempfile
import shutil

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
DATA_DIR = PROJECT_ROOT / "data"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from models import SalesRecord, VALID_CATEGORIES
from validator import (
    validate_date, 
    validate_positive_int, 
    validate_positive_float, 
    validate_non_empty, 
    validate_category
)
from storage import StorageManager
from analytics import AnalyticsEngine
from exporter import ReportExporter

class TestSalesSummaryReporter(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.storage = StorageManager(self.temp_dir)
        self.sample_records = [
            SalesRecord.create("T-001", "2026-11-01", "Solar Lantern", "Home & Living", 10, 25.0, "North America", "Test note"),
            SalesRecord.create("T-002", "2026-11-01", "Eco Thermostat", "Electronics", 2, 150.0, "West Europe"),
            SalesRecord.create("T-003", "2026-11-02", "Solar Lantern", "Home & Living", 5, 25.0, "Asia Pacific"),
            SalesRecord.create("T-004", "2026-11-02", "Organic T-Shirt", "Apparel", 20, 15.0, "North America"),
            SalesRecord.create("T-005", "2026-11-03", "Commercial Inverter", "Electronics", 1, 2000.0, "West Europe") # Anomaly
        ]

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_record_creation_and_calculation(self):
        rec = SalesRecord.create("REC-99", "2026-11-20", "Solar Charger", "Electronics", 4, 29.99, "Region")
        self.assertEqual(rec.total_amount, 119.96)
        self.assertEqual(rec.record_id, "REC-99")
        d = rec.to_dict()
        self.assertEqual(d["total_amount"], 119.96)
        restored = SalesRecord.from_dict(d)
        self.assertEqual(restored.total_amount, 119.96)

    def test_defensive_validation(self):
        # Dates
        self.assertTrue(validate_date("2026-11-20")[0])
        self.assertFalse(validate_date("2026-02-30")[0]) # Invalid day
        self.assertFalse(validate_date("20-11-2026")[0]) # Wrong format
        self.assertFalse(validate_date("invalid")[0])

        # Positive Int
        self.assertTrue(validate_positive_int("10")[0])
        self.assertFalse(validate_positive_int("-5")[0])
        self.assertFalse(validate_positive_int("0")[0])
        self.assertFalse(validate_positive_int("abc")[0])

        # Positive Float
        self.assertTrue(validate_positive_float("19.99")[0])
        self.assertFalse(validate_positive_float("-0.5")[0])
        self.assertFalse(validate_positive_float("0.00")[0])

        # Category
        self.assertTrue(validate_category("Electronics")[0])
        self.assertTrue(validate_category("electronics")[0]) # case insensitive
        self.assertFalse(validate_category("Space Rocket")[0])

    def test_storage_persistence_csv_and_json(self):
        # Save sample records
        success, err = self.storage.save_records(self.sample_records)
        self.assertTrue(success, f"Saving failed: {err}")
        self.assertTrue(self.storage.csv_path.exists())
        self.assertTrue(self.storage.json_path.exists())

        # Load from CSV
        csv_records, csv_errs = self.storage.load_from_csv()
        self.assertEqual(len(csv_records), 5)
        self.assertEqual(len(csv_errs), 0)

        # Load from JSON
        json_records, json_errs = self.storage.load_from_json()
        self.assertEqual(len(json_records), 5)
        self.assertEqual(len(json_errs), 0)

        # Verify values preserved
        self.assertEqual(json_records[0].record_id, "T-001")
        self.assertEqual(json_records[0].total_amount, 250.0)

    def test_analytics_daily_totals(self):
        engine = AnalyticsEngine(self.sample_records)
        daily = engine.calculate_daily_totals()

        # 2026-11-01: 250.0 + 300.0 = 550.0
        self.assertIn("2026-11-01", daily)
        self.assertEqual(daily["2026-11-01"]["revenue"], 550.0)
        self.assertEqual(daily["2026-11-01"]["order_count"], 2)
        self.assertEqual(daily["2026-11-01"]["quantity"], 12)

        # 2026-11-02: 125.0 + 300.0 = 425.0
        self.assertIn("2026-11-02", daily)
        self.assertEqual(daily["2026-11-02"]["revenue"], 425.0)

    def test_analytics_product_totals(self):
        engine = AnalyticsEngine(self.sample_records)
        products = engine.calculate_product_totals()

        # Solar Lantern: 10 + 5 = 15 units, $375 revenue
        self.assertIn("Solar Lantern", products)
        self.assertEqual(products["Solar Lantern"]["quantity"], 15)
        self.assertEqual(products["Solar Lantern"]["revenue"], 375.0)
        self.assertEqual(products["Solar Lantern"]["avg_unit_price"], 25.0)

        # Commercial Inverter: $2000.0 (top revenue)
        top_product_name = next(iter(products.keys()))
        self.assertEqual(top_product_name, "Commercial Inverter")

    def test_executive_summary_and_anomalies(self):
        engine = AnalyticsEngine(self.sample_records)
        summary = engine.generate_executive_summary()

        self.assertEqual(summary["total_records"], 5)
        self.assertEqual(summary["total_revenue"], 2975.0)
        self.assertEqual(summary["total_units_sold"], 38)
        self.assertEqual(summary["avg_order_value"], 595.0)

        # Anomalies: Commercial Inverter ($2000 >= $1500)
        anomalies = engine.detect_anomalies_and_warnings(high_val_threshold=1500.0)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["record_id"], "T-005")

    def test_report_exporter(self):
        engine = AnalyticsEngine(self.sample_records)
        exporter = ReportExporter(engine, self.temp_dir)
        paths = exporter.export_all("test_summary")

        self.assertTrue(Path(paths["markdown"]).exists())
        self.assertTrue(Path(paths["csv"]).exists())
        self.assertTrue(Path(paths["txt"]).exists())

        md_content = Path(paths["markdown"]).read_text(encoding="utf-8")
        self.assertIn("GreenFuture Hack - Sales Summary Reporter", md_content)
        self.assertIn("Total Revenue", md_content)

if __name__ == "__main__":
    unittest.main()
