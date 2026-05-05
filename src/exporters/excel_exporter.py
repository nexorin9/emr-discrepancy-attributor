"""Excel 台账导出器"""
import json
from datetime import datetime
from typing import Optional

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from src.exporters.templates import LEDGER_COLUMNS, RISK_LEVEL_COLORS, DISCREPANCY_TYPE_NAMES, ColumnConfig
from src.storage.repository import DiscrepancyRepository


class ExcelExporter:
    """Excel 台账导出器"""

    def __init__(self, repository: DiscrepancyRepository = None):
        self.repository = repository

    def export(
        self,
        records: list,
        output_path: str = None,
        title: str = "病历差异归因台账",
    ) -> str:
        """导出差异台账到 Excel 文件

        Args:
            records: DiscrepancyRecord list (if not provided, fetches from repository)
            output_path: Output file path (required if records not pre-fetched)
            title: Worksheet title
        """
        # If records not provided, fetch from repository
        if records is None or (isinstance(records, list) and len(records) == 0):
            if not self.repository:
                raise ValueError("Either records or repository must be provided")
            records = self.repository.query(filters={}, limit=10000, offset=0)

        # output_path can be passed as the first argument (records is the actual records list)
        # or as second positional argument
        if isinstance(records, str):
            # records is actually the output_path
            output_path = records
            records = None
            if not self.repository:
                raise ValueError("Repository required when records not provided")
            records = self.repository.query(filters={}, limit=10000, offset=0)

        if not output_path:
            raise ValueError("output_path is required")

        # 创建工作簿
        wb = Workbook()
        ws = wb.active
        ws.title = "差异台账"

        # 写入标题行
        self._write_header(ws, title)

        # 写入数据行
        for row_idx, record in enumerate(records, start=3):
            self._write_row(ws, row_idx, record)

        # 调整列宽
        self._adjust_columns(ws)

        # 保存文件
        wb.save(output_path)
        return output_path

    def _write_header(self, ws: Workbook.active, title: str):
        """写入标题行"""
        # 主标题 - 合并单元格
        ws.merge_cells("A1:P1")
        cell = ws["A1"]
        cell.value = title
        cell.font = Font(name="微软雅黑", size=14, bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.fill = PatternFill(start_color="FF4472C4", end_color="FF4472C4", fill_type="solid")
        cell.font = Font(name="微软雅黑", size=14, bold=True, color="FFFFFFFF")

        # 列标题行
        header_fill = PatternFill(start_color="FFD9E1F2", end_color="FFD9E1F2", fill_type="solid")
        header_font = Font(name="微软雅黑", size=11, bold=True)

        for col_idx, col_config in enumerate(LEDGER_COLUMNS, start=1):
            cell = ws.cell(row=2, column=col_idx)
            cell.value = col_config.header
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

            thin_border = Border(
                left=Side(style="thin"),
                right=Side(style="thin"),
                top=Side(style="thin"),
                bottom=Side(style="thin"),
            )
            cell.border = thin_border

    def _write_row(self, ws: Workbook.active, row_idx: int, record):
        """写入数据行"""
        # Handle both dict and DiscrepancyRecord objects
        if hasattr(record, 'model_dump'):
            # Pydantic model - convert to dict
            record_dict = record.model_dump()
        elif isinstance(record, dict):
            record_dict = record
        else:
            record_dict = {}

        discrepancy = record_dict.get("discrepancy", {})
        attribution = record_dict.get("attribution")

        # 获取风险等级并着色
        risk_level = discrepancy.get("risk_level", "medium").lower()
        risk_color = RISK_LEVEL_COLORS.get(risk_level, "FFFFFFFF")

        # 获取差异类型显示名
        disc_type = discrepancy.get("discrepancy_type", "unknown")
        disc_type_display = DISCREPANCY_TYPE_NAMES.get(disc_type, disc_type)

        # 格式化日期
        detected_at = discrepancy.get("detected_at", "")
        if isinstance(detected_at, str):
            try:
                dt = datetime.fromisoformat(detected_at.replace("Z", "+00:00"))
                detected_at = dt.strftime("%Y-%m-%d %H:%M:%S")
            except (ValueError, AttributeError):
                pass

        reviewed_at = record_dict.get("reviewed_at", "")
        if isinstance(reviewed_at, str) and reviewed_at:
            try:
                dt = datetime.fromisoformat(reviewed_at.replace("Z", "+00:00"))
                reviewed_at = dt.strftime("%Y-%m-%d %H:%M:%S")
            except (ValueError, AttributeError):
                pass

        # 构建行数据
        row_data = [
            discrepancy.get("patient_id", ""),
            disc_type_display,
            discrepancy.get("homepage_field", ""),
            discrepancy.get("homepage_value", ""),
            discrepancy.get("emr_value", ""),
            discrepancy.get("emr_record_id", ""),
            risk_level.upper(),
            discrepancy.get("description", ""),
            detected_at,
            record_dict.get("status", "pending"),
        ]

        # 归因信息
        if attribution:
            reasons = attribution.get("possible_reasons", [])
            if isinstance(reasons, list):
                reasons = "；".join(reasons)
            row_data.append(reasons)

            investigations = attribution.get("suggested_investigation", [])
            if isinstance(investigations, list):
                investigations = "；".join(investigations)
            row_data.append(investigations)

            row_data.append(f"{attribution.get('confidence', 0):.2f}")
        else:
            row_data.extend(["", "", ""])

        row_data.extend([
            record_dict.get("reviewed_by", ""),
            reviewed_at,
            record_dict.get("notes", ""),
        ])

        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        # 写入单元格
        for col_idx, value in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.value = value
            cell.border = thin_border
            cell.alignment = Alignment(wrap_text=True, vertical="top")

            # 风险等级单元格着色
            if col_idx == 7:  # 风险等级列
                cell.fill = PatternFill(start_color=risk_color, end_color=risk_color, fill_type="solid")

    def _adjust_columns(self, ws: Workbook.active):
        """调整列宽"""
        for col_idx, col_config in enumerate(LEDGER_COLUMNS, start=1):
            col_letter = get_column_letter(col_idx)
            ws.column_dimensions[col_letter].width = col_config.width
