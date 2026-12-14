from openpyxl import Workbook
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import os
import warnings
from pathlib import Path
from tempfile import NamedTemporaryFile
from decimal import Decimal

from src.domain.models import (
    BuildingInfo,
    QuantityCoefficients,
    UnitPrices,
    CostRates,
    EstimateResult
)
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


class ExcelExporter:

    TITLE_COLOR = "17365D"
    HEADER_COLOR = "DCE6F1"
    BORDER_COLOR = "B7C9DB"
    WHITE_COLOR = "FFFFFF"

    QUANTITY_FORMAT = "#,##0.00"
    CURRENCY_FORMAT = "#,##0"
    COEFFICIENT_FORMAT = "#,##0.####"
    UNIT_PRICE_FORMAT = "#,##0.##"

    def create_workbook(self) -> Workbook:
        wb = Workbook()

        ws_building = wb.active
        ws_building.title = "建物情報"

        wb.create_sheet("数量表")
        wb.create_sheet("見積書")

        return wb

    def style_title(
        self,
        ws: Worksheet,
        row: int,
        last_column: int,
        title: str
    ) -> None:

        ws.merge_cells(
            start_row=row,
            start_column=1,
            end_row=row,
            end_column=last_column
        )

        cell = ws.cell(row=row, column=1)
        cell.value = title

        cell.font = Font(
            size=16,
            bold=True,
            color=self.WHITE_COLOR
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor=self.TITLE_COLOR
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

        ws.row_dimensions[row].height = 32

    def style_header(
        self,
        ws: Worksheet,
        row: int,
        last_column: int
    ) -> None:

        for column in range(1, last_column + 1):
            cell = ws.cell(row=row, column=column)

            cell.font = Font(bold=True)

            cell.fill = PatternFill(
                fill_type="solid",
                fgColor=self.HEADER_COLOR
            )

            cell.alignment = Alignment(
                horizontal="center",
                vertical="center"
            )

        ws.row_dimensions[row].height = 24

    def style_table_border(
        self,
        ws: Worksheet,
        start_row: int,
        end_row: int,
        last_column: int
    ) -> None:

        side = Side(
            style="thin",
            color=self.BORDER_COLOR
        )

        border = Border(
            left=side,
            right=side,
            top=side,
            bottom=side
        )

        for row in ws.iter_rows(
            min_row=start_row,
            max_row=end_row,
            min_col=1,
            max_col=last_column
        ):
            for cell in row:
                cell.border = border

    def set_column_widths(
        self,
        ws: Worksheet,
        widths: dict[str, float]
    ) -> None:

        for column, width in widths.items():
            ws.column_dimensions[column].width = width

    def append_notes(
        self,
        ws: Worksheet,
        last_column: int,
        title: str,
        notes: list[str]
    ) -> None:

        header_row = ws.max_row + 2

        ws.merge_cells(
            start_row=header_row,
            start_column=1,
            end_row=header_row,
            end_column=last_column
        )

        ws.cell(
            row=header_row,
            column=1,
            value=title
        )

        self.style_header(
            ws,
            header_row,
            last_column
        )

        for row_number, note in enumerate(
            notes,
            start=header_row + 1
        ):
            ws.merge_cells(
                start_row=row_number,
                start_column=1,
                end_row=row_number,
                end_column=last_column
            )

            cell = ws.cell(
                row=row_number,
                column=1,
                value=note
            )

            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True
            )

            ws.row_dimensions[row_number].height = 36

    def write_building_sheet(
        self,
        ws: Worksheet,
        building: BuildingInfo,
        result: EstimateResult
    ) -> None:

        self.style_title(ws, 1, 3, "建物情報")

        ws.append([])
        ws.append(["項目", "入力値", "単位"])

        ws.append(["建物名称", building.name, ""])

        # 建物名称をExcelの数式として扱わせない
        ws["B4"].data_type = "s"

        ws.append(["階数", building.floor_count, "階"])

        ws.append(["延べ床面積", result.total_area, "㎡"])

        ws["B6"].number_format = self.QUANTITY_FORMAT

        self.style_header(ws, 3, 3)
        self.style_table_border(ws, 3, 6, 3)

        ws.append([])
        ws.append(["階", "床面積", "単位"])

        self.style_header(ws, 8, 3)

        for floor, area in sorted(
            building.floor_areas.items()
        ):
            ws.append([f"{floor}階", area, "㎡"])

            ws.cell(
                row=ws.max_row,
                column=2
            ).number_format = self.QUANTITY_FORMAT

        ws.append(["合計", result.total_area, "㎡"])

        total_row = ws.max_row

        self.style_header(ws, total_row, 3)

        ws.cell(
            row=total_row,
            column=2
        ).number_format = self.QUANTITY_FORMAT

        self.style_table_border(ws, 8, total_row, 3)

        self.set_column_widths(
            ws,
            {"A": 22, "B": 32, "C": 12}
        )

        self.append_notes(
            ws,
            3,
            "算定条件・システム情報",
            [
                f"構造形式：{STRUCTURE_TYPE}",
                f"システムバージョン：{SYSTEM_VERSION}",
                f"算定対象：{ESTIMATE_SCOPE}",
                EXCLUDED_SCOPE,
                ESTIMATE_NOTICE,
            ]
        )

    def write_quantity_sheet(
        self,
        ws: Worksheet,
        coefficients: QuantityCoefficients,
        result: EstimateResult
    ) -> None:

        self.style_title(ws, 1, 5, "概算数量表")

        ws.append([])
        ws.append([
            "工事項目",
            "数量係数",
            "係数単位",
            "概算数量",
            "単位"
        ])

        rows = [
            [
                "コンクリート",
                coefficients.concrete,
                "m³/㎡",
                result.concrete_volume,
                "m³"
            ],
            [
                "鉄筋",
                coefficients.rebar,
                "kg/m³",
                result.rebar_weight,
                "t"
            ],
            [
                "型枠",
                coefficients.formwork,
                "㎡/㎡",
                result.formwork_area,
                "㎡"
            ]
        ]

        for row in rows:
            ws.append(row)

            ws.cell(
                row=ws.max_row,
                column=2
            ).number_format = self.COEFFICIENT_FORMAT

            ws.cell(
                row=ws.max_row,
                column=4
            ).number_format = self.QUANTITY_FORMAT

        self.style_header(ws, 3, 5)
        self.style_table_border(ws, 3, 6, 5)

        ws.append([])

        ws.merge_cells("A8:E8")
        ws["A8"] = "算定根拠"
        self.style_header(ws, 8, 5)

        notes = [
            "コンクリート：延べ床面積 × 数量係数",
            "鉄筋：コンクリート体積 × 数量係数 ÷ 1,000",
            "型枠：延べ床面積 × 数量係数",
            "対象範囲：RC造の上部構造",
            "基礎・杭・仕上げ・設備工事は対象外",
            "数量係数は概算用の参考値です。"
        ]

        for row_number, note in enumerate(notes, start=9):
            ws.merge_cells(
                start_row=row_number,
                start_column=1,
                end_row=row_number,
                end_column=5
            )

            ws.cell(
                row=row_number,
                column=1,
                value=note
            )

        self.set_column_widths(
            ws,
            {
                "A": 24,
                "B": 16,
                "C": 16,
                "D": 20,
                "E": 12
            }
        )

        self.append_notes(
            ws,
            5,
            "数量係数の設定根拠",
            [
                COEFFICIENT_BASIS,
                "初期設定値は利用者が変更できます。",
            ]
        )

    def write_estimate_sheet(
        self,
        ws: Worksheet,
        prices: UnitPrices,
        rates: CostRates,
        result: EstimateResult
    ) -> None:

        self.style_title(ws, 1, 5, "概算見積書")

        ws.append([])
        ws.append([
            "工事項目",
            "数量",
            "単位",
            "単価（円）",
            "金額（円）"
        ])

        rows = [
            [
                "コンクリート",
                result.concrete_volume,
                "m³",
                prices.concrete,
                result.concrete_cost
            ],
            [
                "鉄筋",
                result.rebar_weight,
                "t",
                prices.rebar,
                result.rebar_cost
            ],
            [
                "型枠",
                result.formwork_area,
                "㎡",
                prices.formwork,
                result.formwork_cost
            ]
        ]

        for row in rows:
            ws.append(row)

            row_number = ws.max_row

            ws.cell(
                row=row_number,
                column=2
            ).number_format = self.QUANTITY_FORMAT

            ws.cell(
                row=row_number,
                column=4
            ).number_format = self.UNIT_PRICE_FORMAT

            ws.cell(
                row=row_number,
                column=5
            ).number_format = self.CURRENCY_FORMAT

        self.style_header(ws, 3, 5)
        self.style_table_border(ws, 3, 6, 5)
        ws.append([])

        summary_rows = [
            [
                "直接工事費",
                result.direct_cost
            ],
            [
                f"諸経費（{rates.overhead_rate}%）",
                result.overhead_cost
            ],
            [
                "税抜合計",
                result.subtotal
            ],
            [
                f"消費税（{rates.tax_rate}%）",
                result.tax_amount
            ],
            [
                "税込合計",
                result.total_cost
            ],
            [
                "平米当たり直接工事費（円/㎡）",
                result.cost_per_area
            ]
        ]

        for row_number, (label, value) in enumerate(
            summary_rows,
            start=8
        ):
            ws.merge_cells(
                start_row=row_number,
                start_column=1,
                end_row=row_number,
                end_column=4
            )

            ws.cell(
                row=row_number,
                column=1,
                value=label
            )

            amount_cell = ws.cell(
                row=row_number,
                column=5,
                value=value
            )

            amount_cell.number_format = self.CURRENCY_FORMAT

            if row_number in (8, 10, 13):
                self.style_header(ws, row_number, 5)

            elif row_number == 12:
                for column in range(1, 6):
                    cell = ws.cell(
                        row=row_number,
                        column=column
                    )

                    cell.font = Font(
                        bold=True,
                        color=self.WHITE_COLOR,
                        size=12
                    )

                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor=self.TITLE_COLOR
                    )

                ws.row_dimensions[row_number].height = 28

            amount_cell.alignment = Alignment(
                horizontal="right",
                vertical="center"
            )

        self.style_table_border(ws, 8, 13, 5)

        notes = [
            "金額＝数量 × 単価（円単位に丸め）",
            "諸経費＝直接工事費 × 諸経費率 ÷ 100",
            "税抜合計＝直接工事費 ＋ 諸経費",
            "消費税＝税抜合計 × 消費税率 ÷ 100",
            "税込合計＝税抜合計 ＋ 消費税",
            "平米単価＝直接工事費 ÷ 延べ床面積",
            "対象範囲：RC造の上部構造",
            "単価は概算用の仮設定値です。",
            "実際の工事費を保証するものではありません。"
        ]

        for row_number, note in enumerate(
            notes,
            start=15
        ):
            ws.merge_cells(
                start_row=row_number,
                start_column=1,
                end_row=row_number,
                end_column=5
            )

            ws.cell(
                row=row_number,
                column=1,
                value=note
            )

        self.set_column_widths(
            ws,
            {
                "A": 24,
                "B": 16,
                "C": 10,
                "D": 20,
                "E": 24
            }
        )
        self.append_notes(
            ws,
            5,
            "設定根拠・評価指標",
            [
                UNIT_PRICE_BASIS,
                UNIT_PRICE_SCOPE,
                OVERHEAD_RATE_BASIS,
                PRIMARY_COST_BASIS,
                SUPPLEMENTARY_COST_BASIS,
                ESTIMATE_NOTICE,
            ]
        )

    def save_workbook_safely(
        self,
        wb: Workbook,
        path: Path,
        overwrite: bool = False,
        expected_stat: os.stat_result | None = None
    ) -> None:

        if path.suffix.lower() != ".xlsx":
            raise ValueError(
                "拡張子は.xlsxを指定してください。"
            )

        if not path.parent.is_dir():
            raise FileNotFoundError(
                "保存先フォルダが存在しません。"
            )

        if path.is_symlink():
            raise OSError(
                "シンボリックリンクは保存先に指定できません。"
            )

        if path.exists():
            if not path.is_file():
                raise OSError(
                    "保存先にファイル以外が存在します。"
                )

            if not overwrite:
                raise FileExistsError(
                    "同名のファイルが既に存在します。"
                )

            if expected_stat is None:
                expected_stat = path.stat()

        temp_path: Path | None = None

        try:
            with NamedTemporaryFile(
                suffix=".xlsx",
                dir=path.parent,
                delete=False
            ) as temp_file:

                temp_path = Path(temp_file.name)

            wb.save(temp_path)

            if overwrite:
                if path.is_symlink():
                    raise OSError(
                        "保存先が変更されました。"
                    )

                if expected_stat is not None:
                    if (
                        not path.is_file()
                        or self.get_file_signature(path.stat())
                        != self.get_file_signature(expected_stat)
                    ):
                        raise OSError(
                            "保存先が変更されました。"
                        )

                    os.replace(temp_path, path)

                else:
                    os.link(temp_path, path)

            else:
                os.link(temp_path, path)


        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)

                except OSError as e:
                    warnings.warn(
                        f"一時ファイルを削除できませんでした："
                        f"{temp_path}（{e}）",
                        RuntimeWarning
                    )

    def export(
        self,
        building: BuildingInfo,
        coefficients: QuantityCoefficients,
        prices: UnitPrices,
        rates: CostRates,
        result: EstimateResult,
        path: Path,
        overwrite: bool = False,
        expected_stat: os.stat_result | None = None
    ) -> None:

        wb = self.create_workbook()

        try:
            self.write_building_sheet(
                wb["建物情報"],
                building,
                result
            )

            self.write_quantity_sheet(
                wb["数量表"],
                coefficients,
                result
            )

            self.write_estimate_sheet(
                wb["見積書"],
                prices,
                rates,
                result
            )
            
            for ws in wb.worksheets:
                self.configure_print_settings(ws)

            self.validate_excel_precision(wb)

            self.save_workbook_safely(
                wb,
                path,
                overwrite=overwrite,
                expected_stat=expected_stat
            )

        finally:
            wb.close()

    def validate_excel_precision(self, wb: Workbook) -> None:
        for ws in wb.worksheets:

            for row in ws.iter_rows():

                for cell in row:
                    value = cell.value

                    if isinstance(value, bool):
                        continue

                    if not isinstance(
                        value, (int, float, Decimal)
                    ):
                        continue

                    number = Decimal(str(value))

                    if not number.is_finite():
                        raise ExcelPrecisionError(
                            f"{ws.title}の{cell.coordinate}に有限ではない数値があります。"
                        )

                    digits = "".join(
                        str(digit) for digit in number.as_tuple().digits
                    )
                    significant_digits = len(digits.rstrip("0"))

                    if significant_digits > 15:
                        raise ExcelPrecisionError(
                            f"{ws.title}の{cell.coordinate}がExcelの数値精度制限を超えています。"
                        )

    def get_file_signature(
        self,
        file_stat: os.stat_result
    ) -> tuple[int, int, int, int, int]:

        return (
            file_stat.st_dev,
            file_stat.st_ino,
            file_stat.st_size,
            file_stat.st_mtime_ns,
            file_stat.st_ctime_ns
        )

    def configure_print_settings(
        self,
        ws: Worksheet
    ) -> None:

        # 用紙サイズ・印刷方向
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT

        # ページ数に合わせて拡大・縮小
        ws.sheet_properties.pageSetUpPr.fitToPage = True

        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0

        # 水平方向の中央配置
        ws.print_options.horizontalCentered = True

        # 余白設定
        ws.page_margins.left = 0.3
        ws.page_margins.right = 0.3
        ws.page_margins.top = 0.5
        ws.page_margins.bottom = 0.5

        # 印刷範囲
        ws.print_area = ws.dimensions

        # グリッド線の非表示
        ws.sheet_view.showGridLines = False