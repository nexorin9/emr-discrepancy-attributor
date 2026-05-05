"""Tests for homepage adapter."""
import pytest
from pathlib import Path

from src.adapters.homepage_adapter import HomepageAdapter
from src.models import HomepageField


class TestHomepageAdapter:
    """Tests for HomepageAdapter class."""

    def test_load_excel_file(self, tmp_path):
        """Test loading data from Excel file."""
        # Create a simple xlsx file
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["patient_id", "name", "age", "gender", "department"])
        ws.append(["P001", "张三", "45", "男", "骨科"])
        ws.append(["P002", "李四", "32", "女", "内科"])

        excel_file = tmp_path / "test_homepage.xlsx"
        wb.save(str(excel_file))

        adapter = HomepageAdapter()
        records = adapter.load(str(excel_file))

        assert "P001" in records
        assert "P002" in records
        assert len(records["P001"]) == 5  # 5 fields

    def test_load_csv_file(self, tmp_path):
        """Test loading data from CSV file."""
        csv_content = """patient_id,name,age,gender,department
P001,张三,45,男,骨科
P002,李四,32,女,内科
"""
        csv_file = tmp_path / "test_homepage.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        adapter = HomepageAdapter()
        records = adapter.load(str(csv_file))

        assert "P001" in records
        assert "P002" in records
        assert len(records["P001"]) == 5

    def test_field_mapping(self, tmp_path):
        """Test custom field mapping."""
        csv_content = """patientID,patientName,age,gender,dept
P001,王五,50,男,外科
"""
        csv_file = tmp_path / "mapped_homepage.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        mapping = {
            "patientID": "patient_id",
            "patientName": "name",
            "dept": "department",
        }
        adapter = HomepageAdapter(field_mapping=mapping)
        records = adapter.load(str(csv_file))

        assert "P001" in records
        # Check that fields are properly mapped
        field_names = [f.field_name for f in records["P001"]]
        assert "patient_id" in field_names
        assert "name" in field_names

    def test_get_field(self, tmp_path):
        """Test getting a specific field value."""
        csv_content = """patient_id,name,age
P001,张三,45
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        adapter = HomepageAdapter()
        records = adapter.load(str(csv_file))

        name = adapter.get_field("P001", "name", records)
        assert name == "张三"

        age = adapter.get_field("P001", "age", records)
        assert age == "45"

    def test_get_all_fields(self, tmp_path):
        """Test getting all fields for a patient."""
        csv_content = """patient_id,name,age
P001,张三,45
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        adapter = HomepageAdapter()
        records = adapter.load(str(csv_file))

        all_fields = adapter.get_all_fields("P001", records)
        assert all_fields["name"] == "张三"
        assert all_fields["age"] == "45"

    def test_patient_not_found(self, tmp_path):
        """Test getting field for nonexistent patient."""
        csv_content = """patient_id,name
P001,张三
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        adapter = HomepageAdapter()
        records = adapter.load(str(csv_file))

        result = adapter.get_field("P999", "name", records)
        assert result is None

    def test_unsupported_format(self):
        """Test loading unsupported file format raises error."""
        adapter = HomepageAdapter()
        with pytest.raises(ValueError, match="Unsupported file format"):
            adapter.load("/some/path/file.txt")