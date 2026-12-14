import unittest
import os
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from openpyxl import load_workbook
from src.application.estimate_service import EstimateService
from src.domain.models import BuildingInfo, CalculationStatus
from src.infrastructure.excel_exporter import ExcelExporter
from src.exceptions import ExcelPrecisionError
from src.domain.defaults import (
    SYSTEM_VERSION,
    STRUCTURE_TYPE,
    ESTIMATE_SCOPE,
    EXCLUDED_SCOPE,
    COEFFICIENT_BASIS,
    UNIT_PRICE_BASIS,
    UNIT_PRICE_SCOPE,
    OVERHEAD_RATE_BASIS,
    PRIMARY_COST_BASIS,
    SUPPLEMENTARY_COST_BASIS,
    ESTIMATE_NOTICE,
)


class TestExcelExporter(unittest.TestCase):

    def setUp(self) -> None:
        self.service = EstimateService()
        self.exporter = ExcelExporter()

        self.building = BuildingInfo(
            name="RC造事務所",
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180"),
                3: Decimal("150")
            }
        )

        self.service.set_building(self.building)

        self.result = self.service.calculate()

    def test_create_workbook(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            self.assertEqual(
                wb.sheetnames,
                ["建物情報", "数量表", "見積書"]
            )
        finally:
            wb.close()

    def test_write_building_sheet(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            ws = wb["建物情報"]

            self.exporter.write_building_sheet(
                ws,
                self.building,
                self.result
            )

            self.assertEqual(ws["B4"].value, "RC造事務所")
            self.assertEqual(ws["B5"].value, 3)
            self.assertEqual(ws["B6"].value, Decimal("530"))

            self.assertEqual(ws["B9"].value, Decimal("200"))
            self.assertEqual(ws["B10"].value, Decimal("180"))
            self.assertEqual(ws["B11"].value, Decimal("150"))
            self.assertEqual(ws["B12"].value, Decimal("530"))

        finally:
            wb.close()

    def test_write_quantity_sheet(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            ws = wb["数量表"]

            self.exporter.write_quantity_sheet(
                ws,
                self.service.coefficients,
                self.result
            )

            self.assertEqual(ws["B4"].value, Decimal("0.6"))
            self.assertEqual(ws["B5"].value, Decimal("150"))
            self.assertEqual(ws["B6"].value, Decimal("3.5"))

            self.assertEqual(ws["D4"].value, Decimal("318.0"))
            self.assertEqual(ws["D5"].value, Decimal("47.70"))
            self.assertEqual(ws["D6"].value, Decimal("1855"))

        finally:
            wb.close()

    def test_write_estimate_sheet(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            ws = wb["見積書"]

            self.exporter.write_estimate_sheet(
                ws,
                self.service.prices,
                self.service.rates,
                self.result
            )

            self.assertEqual(ws["D4"].value, Decimal("35000"))
            self.assertEqual(ws["D5"].value, Decimal("300000"))
            self.assertEqual(ws["D6"].value, Decimal("17000"))

            self.assertEqual(ws["E4"].value, Decimal("11130000"))
            self.assertEqual(ws["E5"].value, Decimal("14310000"))
            self.assertEqual(ws["E6"].value, Decimal("31535000"))

            self.assertEqual(ws["E8"].value, Decimal("56975000"))
            self.assertEqual(ws["E9"].value, Decimal("0"))
            self.assertEqual(ws["E10"].value, Decimal("56975000"))
            self.assertEqual(ws["E11"].value, Decimal("5697500"))
            self.assertEqual(ws["E12"].value, Decimal("62672500"))
            self.assertEqual(ws["E13"].value, Decimal("107500"))

        finally:
            wb.close()

    def test_save_new_workbook(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.xlsx"

                self.exporter.save_workbook_safely(wb, path)

                self.assertTrue(path.is_file())

        finally:
            wb.close()

    def test_save_without_overwrite(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.xlsx"
                path.write_bytes(b"original data")

                with self.assertRaises(FileExistsError):
                    self.exporter.save_workbook_safely(
                        wb, path
                    )

                self.assertEqual(
                    path.read_bytes(),
                    b"original data"
                )

        finally:
            wb.close()
    def test_save_with_overwrite(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.xlsx"
                path.write_bytes(b"original data")

                self.exporter.save_workbook_safely(
                    wb,
                    path,
                    overwrite=True
                )

                saved_wb = load_workbook(path)

                try:
                    self.assertEqual(
                        saved_wb.sheetnames,
                        ["建物情報", "数量表", "見積書"]
                    )
                finally:
                    saved_wb.close()

        finally:
            wb.close()

    def test_save_invalid_extension(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.txt"

                with self.assertRaises(ValueError):
                    self.exporter.save_workbook_safely(
                        wb, path
                    )

        finally:
            wb.close()

    def test_save_missing_directory(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = (
                    Path(temp_dir)
                    / "missing"
                    / "estimate.xlsx"
                )

                with self.assertRaises(FileNotFoundError):
                    self.exporter.save_workbook_safely(
                        wb, path
                    )

        finally:
            wb.close()

    def test_save_failure_preserves_file(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.xlsx"
                path.write_bytes(b"original data")

                def fail_save(temp_path):
                    Path(temp_path).write_bytes(
                        b"partial data"
                    )
                    raise OSError("テスト用保存エラー")

                with patch.object(
                    wb,
                    "save",
                    side_effect=fail_save
                ):
                    with self.assertRaises(OSError):
                        self.exporter.save_workbook_safely(
                            wb,
                            path,
                            overwrite=True
                        )

                self.assertEqual(
                    path.read_bytes(),
                    b"original data"
                )

        finally:
            wb.close()

    def test_temporary_file_cleanup(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.xlsx"

                self.exporter.save_workbook_safely(
                    wb, path
                )

                self.assertEqual(
                    list(Path(temp_dir).iterdir()),
                    [path]
                )

                with patch.object(
                    wb,
                    "save",
                    side_effect=OSError("保存エラー")
                ):
                    with self.assertRaises(OSError):
                        self.exporter.save_workbook_safely(
                            wb,
                            path,
                            overwrite=True
                        )

                self.assertEqual(
                    list(Path(temp_dir).iterdir()),
                    [path]
                )

        finally:
            wb.close()

    def test_save_detects_changed_file(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.xlsx"
                path.write_bytes(b"original data")

                original_stat = path.stat()

                # 上書き確認後に別の処理が変更した状況
                path.write_bytes(b"changed file data")

                with self.assertRaises(OSError):
                    self.exporter.save_workbook_safely(
                        wb,
                        path,
                        overwrite=True,
                        expected_stat=original_stat
                    )

                self.assertEqual(
                    path.read_bytes(),
                    b"changed file data"
                )

                self.assertEqual(
                    list(Path(temp_dir).iterdir()),
                    [path]
                )

        finally:
            wb.close()

    def test_export_workbook(self) -> None:
        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            self.exporter.export(
                building=self.building,
                coefficients=self.service.coefficients,
                prices=self.service.prices,
                rates=self.service.rates,
                result=self.result,
                path=path
            )

            self.assertTrue(path.is_file())

            wb = load_workbook(path)

            try:
                self.assertEqual(
                    wb.sheetnames,
                    ["建物情報", "数量表", "見積書"]
                )

                self.assertEqual(
                    wb["建物情報"]["B4"].value,
                    "RC造事務所"
                )

                self.assertEqual(
                    wb["建物情報"]["B6"].value,
                    530
                )

                self.assertEqual(
                    wb["数量表"]["D4"].value,
                    318
                )

                self.assertEqual(
                    Decimal(str(wb["数量表"]["D5"].value)),
                    Decimal("47.7")
                )

                self.assertEqual(
                    wb["見積書"]["E12"].value,
                    62672500
                )

            finally:
                wb.close()

    def test_excel_precision_valid(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            ws = wb["建物情報"]
            ws["A1"] = Decimal("123456789012345")

            self.exporter.validate_excel_precision(wb)

        finally:
            wb.close()

    def test_excel_precision_invalid(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            ws = wb["建物情報"]
            ws["A1"] = Decimal("1234567890123456")

            with self.assertRaises(ValueError):
                self.exporter.validate_excel_precision(wb)

        finally:
            wb.close()

    def test_save_workbook_modified_timestamp(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.xlsx"
                path.write_bytes(b"original")

                original_stat = path.stat()

                os.utime(
                    path,
                    ns=(
                        original_stat.st_atime_ns,
                        original_stat.st_mtime_ns + 2_000_000_000
                    )
                )

                with self.assertRaises(OSError):
                    self.exporter.save_workbook_safely(
                        wb,
                        path,
                        overwrite=True,
                        expected_stat=original_stat
                    )

                self.assertEqual(
                    path.read_bytes(),
                    b"original"
                )

                self.assertEqual(
                    list(Path(temp_dir).iterdir()),
                    [path]
                )

        finally:
            wb.close()

    def test_building_name_as_string(self) -> None:
        building = BuildingInfo(
            name="=1+1",
            floor_areas={1: Decimal("200")}
        )

        self.service.set_building(building)
        self.service.calculate()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            self.service.export_excel(path)

            wb = load_workbook(path)

            try:
                cell = wb["建物情報"]["B4"]

                self.assertEqual(
                    cell.value,
                    "=1+1"
                )

                self.assertEqual(
                    cell.data_type,
                    "s"
                )

            finally:
                wb.close()

    def test_export_print_settings(self) -> None:
        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            self.service.export_excel(path)

            wb = load_workbook(path)

            try:
                for ws in wb.worksheets:
                    with self.subTest(sheet=ws.title):

                        self.assertEqual(
                            ws.page_setup.paperSize,
                            int(ws.PAPERSIZE_A4)
                        )

                        self.assertEqual(
                            ws.page_setup.orientation,
                            "portrait"
                        )

                        self.assertTrue(
                            ws.sheet_properties.pageSetUpPr.fitToPage
                        )

                        self.assertEqual(
                            ws.page_setup.fitToWidth,
                            1
                        )

                        self.assertEqual(
                            ws.page_setup.fitToHeight,
                            0
                        )

                        self.assertTrue(
                            ws.print_options.horizontalCentered
                        )

                        self.assertFalse(
                            ws.sheet_view.showGridLines
                        )

                        self.assertAlmostEqual(
                            ws.page_margins.left,
                            0.3
                        )

                        self.assertIsNotNone(
                            ws.print_area
                        )

            finally:
                wb.close()

    def test_export_precision_error(self) -> None:
        service = EstimateService()

        building = BuildingInfo(
            name="数値精度テスト",
            floor_areas={
                floor: Decimal("999999.99")
                for floor in range(1, 101)
            }
        )

        service.set_building(building)

        coefficients = service.coefficients
        coefficients.concrete = Decimal("9999.9999")
        service.set_coefficients(coefficients)

        prices = service.prices
        prices.concrete = Decimal("99999999.99")
        service.set_unit_prices(prices)

        result_before = service.calculate()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "precision_test.xlsx"

            with self.assertRaises(ExcelPrecisionError):
                service.export_excel(path)

            self.assertFalse(path.exists())

            self.assertEqual(
                service.result,
                result_before
            )

            self.assertEqual(
                service.status,
                CalculationStatus.CALCULATED
            )

            # 既存ファイルがある場合
            original_data = b"original file"
            path.write_bytes(original_data)

            with self.assertRaises(ExcelPrecisionError):
                service.export_excel(
                    path,
                    overwrite=True
                )

            self.assertEqual(
                path.read_bytes(),
                original_data
            )

            self.assertEqual(service.result, result_before)
            self.assertEqual(
                service.status,
                CalculationStatus.CALCULATED
            )

            self.assertEqual(
                list(Path(temp_dir).iterdir()),
                [path]
            )


    def test_cleanup_failure_after_success(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.xlsx"

                with patch.object(
                    Path,
                    "unlink",
                    side_effect=OSError("テスト用削除エラー")
                ):
                    with self.assertWarns(RuntimeWarning):
                        self.exporter.save_workbook_safely(
                            wb, path
                        )

                self.assertTrue(path.is_file())

                saved_wb = load_workbook(path)

                try:
                    self.assertEqual(
                        saved_wb.sheetnames,
                        ["建物情報", "数量表", "見積書"]
                    )
                finally:
                    saved_wb.close()

        finally:
            wb.close()


    def test_cleanup_failure_preserves_original_error(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.xlsx"
                original_data = b"original data"
                path.write_bytes(original_data)

                with patch.object(
                    wb,
                    "save",
                    side_effect=OSError("テスト用保存エラー")
                ):
                    with patch.object(
                        Path,
                        "unlink",
                        side_effect=OSError("テスト用削除エラー")
                    ):
                        with self.assertWarns(RuntimeWarning):
                            with self.assertRaisesRegex(
                                OSError,
                                "テスト用保存エラー"
                            ):
                                self.exporter.save_workbook_safely(
                                    wb,
                                    path,
                                    overwrite=True
                                )

                self.assertEqual(
                    path.read_bytes(),
                    original_data
                )

        finally:
            wb.close()

    def test_replace_failure_preserves_file(self) -> None:
        wb = self.exporter.create_workbook()

        try:
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "estimate.xlsx"
                path.write_bytes(b"original data")

                # ファイル置換時にエラーを発生させる
                with patch(
                    "src.infrastructure.excel_exporter.os.replace",
                    side_effect=OSError("テスト用置換エラー")
                ) as mock_replace:

                    with self.assertRaisesRegex(OSError, "テスト用置換エラー"):
                        self.exporter.save_workbook_safely(
                            wb,
                            path,
                            overwrite=True
                        )

                    # 置換処理まで到達したことを確認
                    mock_replace.assert_called_once()

                # 既存ファイルの内容が保持されていること
                self.assertEqual(
                    path.read_bytes(),
                    b"original data"
                )

                # 一時ファイルが残っていないこと
                self.assertEqual(
                    list(Path(temp_dir).iterdir()),
                    [path]
                )

        finally:
            wb.close()

    def test_export_contains_estimate_basis(self):
        service = EstimateService()

        service.set_building(
            BuildingInfo(
                name="説明情報確認用建物",
                floor_areas={
                    1: Decimal("200"),
                    2: Decimal("200"),
                }
            )
        )

        service.calculate()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            service.export_excel(path)

            wb = load_workbook(path)

            try:
                expected_notes = {
                    "建物情報": [
                        f"構造形式：{STRUCTURE_TYPE}",
                        f"システムバージョン：{SYSTEM_VERSION}",
                        f"算定対象：{ESTIMATE_SCOPE}",
                        EXCLUDED_SCOPE,
                        ESTIMATE_NOTICE,
                    ],
                    "数量表": [
                        COEFFICIENT_BASIS,
                    ],
                    "見積書": [
                        UNIT_PRICE_BASIS,
                        UNIT_PRICE_SCOPE,
                        OVERHEAD_RATE_BASIS,
                        PRIMARY_COST_BASIS,
                        SUPPLEMENTARY_COST_BASIS,
                        ESTIMATE_NOTICE,
                    ],
                }

                for sheet_name, notes in expected_notes.items():
                    ws = wb[sheet_name]

                    values = [
                        cell.value
                        for row in ws.iter_rows()
                        for cell in row
                    ]

                    for note in notes:
                        with self.subTest(
                            sheet=sheet_name,
                            note=note
                        ):
                            self.assertIn(note, values)

            finally:
                wb.close()


if __name__ == "__main__":
    unittest.main()