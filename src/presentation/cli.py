from pathlib import Path
import os
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from src.exceptions import ExcelPrecisionError

from src.domain.validator import (
    validate_floor_count,
    validate_floor_area,
    validate_decimal_range,
    validate_decimal_places
)
from src.application.estimate_service import EstimateService
from src.domain.models import (
    BuildingInfo,
    CalculationStatus
)
from src.domain.defaults import (
    SYSTEM_VERSION,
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


class EstimateCLI:

    def __init__(self, service: EstimateService) -> None: 
        self._service = service

    def show_main_menu(self) -> None:
        print("=" * 45)
        print("建築概算数量・見積書自動作成システム")
        print(f"Version {SYSTEM_VERSION}")
        print("=" * 45)
        print(f"\n現在の状態：{self._service.status.value}\n")

        print("-" * 45)
        print("\n[1] 建物情報・床面積の入力")
        print("[2] 数量係数・単価等の設定")
        print("[3] 概算数量・工事費の計算")
        print("[4] 計算結果の表示")
        print("[5] Excel出力\n")
        print("[0] 終了\n")
        print("-" * 45)

    def run(self) -> None:
        while True:
            self.show_main_menu()
            choice = input("メニューを選択してください：").strip()

            if choice == "1":
                self.run_building_menu()
            elif choice == "2":
                self.run_settings_menu()
            elif choice == "3":
                self.execute_calculation()
            elif choice == "4":
                self.show_calculation_result()
            elif choice == "5":
                self.export_excel()
            elif choice == "0":
                print("\n入力したデータは保存されません。")
                confirm = self.confirm_exit()
                if confirm:
                    print("\nシステムを終了します。")
                    break
            else:
                print("無効なメニュー番号です。")

    def confirm_exit(self) -> bool:
        return self.input_yes_no("終了しますか？（y/n）：")

    def input_text(self, prompt: str) -> str | None:
        while True:
            text = input(prompt).strip()
            if text.lower() == "cancel":
                return None
            elif text == "":
                print("文字列を入力してください。")
            else:
                return text

    def input_int(self, prompt: str) -> int | None:
        while True:
            value = self.input_text(prompt)
            if value is None:
                return None
            try:
                return int(value)
            except ValueError:
                print("整数を入力してください。")

    def input_decimal(self, prompt: str) -> Decimal | None:
        while True:
            value = self.input_text(prompt)
            if value is None:
                return None
            try:
                return Decimal(value)
            except InvalidOperation:
                print("数値を入力してください。")

    def input_yes_no(self, prompt: str) -> bool:
        while True:
            decision = input(prompt).strip().lower()
            if decision == "y":
                return True
            elif decision == "n":
                return False
            else:
                print("yもしくはnと入力してください。")

    def show_building_menu(self) -> None:
        print("=" * 45)
        print("建物情報サブメニュー")
        print("=" * 45)
        print("\n[1] 建物情報登録・変更")
        print("[2] 床面積一括入力")
        print("[3] 床面積個別入力")
        print("[4] 建物情報表示")
        print("[0] 戻る\n")
        print("-" * 45)

    def run_building_menu(self) -> None:
        while True:
            self.show_building_menu()
            choice = input("メニューを選択してください：").strip()

            if choice == "1":
                self.register_building()
            elif choice == "2":
                self.input_bulk_floor_areas()
            elif choice == "3":
                self.input_individual_floor_area()
            elif choice == "4":
                self.show_building_info()
            elif choice == "0":
                print("\nメインメニューへ戻ります")
                break
            else:
                print("無効なメニュー番号です。")

    def register_building(self) -> None:
        print("=" * 45)
        print("建物情報の登録・変更")
        print("=" * 45)
        old_building = self._service.building
        print("\n※ cancel と入力すると登録を中止できます。")
        if old_building is not None:
            print(f"現在の建物名称：{old_building.name}")
            print(f"現在の階数：{old_building.floor_count}階")
        name = self.input_text("建物名称：")
        if name is None:
            print("登録中止")
            return

        while True:
            floors = self.input_int("階数（1～100階）：")
            if floors is None:
                print("登録中止")
                return
            try:
                validate_floor_count(floors)
                break
            except ValueError as e:
                print(e)
        floor_areas: dict[int, Decimal] = {}

        if old_building is not None:
            if floors < old_building.floor_count:
                print("\n【削除される階】")

                for floor in range(
                    floors + 1,
                    old_building.floor_count + 1
                ):
                    print(
                        f"{floor}階："
                        f"{old_building.floor_areas[floor]:,.2f}㎡"
                    )
                if not self.input_yes_no(
                    "対象階を削除しますか？（y/n）："
                ):
                    print("登録中止")
                    return
            floor_areas = {
                floor: area
                for floor, area in
                old_building.floor_areas.items()
                if floor <= floors
            }
        print("\n【各階の床面積入力】")
        for floor in range(1, floors + 1):
            if floor in floor_areas:
                print(
                    f"{floor}階："
                    f"{floor_areas[floor]:,.2f}㎡（保持）"
                )
                continue
            while True:
                area = self.input_decimal(
                    f"{floor}階の床面積（㎡）："
                )
                if area is None:
                    print("登録中止")
                    return
                try:
                    validate_floor_area(floor, area)
                    floor_areas[floor] = area
                    break
                except ValueError as e:
                    print(e)
        building = BuildingInfo(
            name=name,
            floor_areas=floor_areas
        )
        try:
            self._service.set_building(building)
        except ValueError as e:
            print(e)
            return
        print("\n建物情報を登録・更新しました。")
        print(f"建物名称：{name}")
        print(f"階数：{floors}階")
    
    def input_bulk_floor_areas(self) -> None:
        print("=" * 45)
        print("床面積一括入力")
        print("=" * 45)
        building = self._service.building
        if building is None:
            print("建物情報が登録されていません。")
            return
        print(f"建物名称：{building.name}")
        print(f"階数：{building.floor_count}階")
        while True:
            area = self.input_decimal(
                "全階共通の床面積（㎡）："
            )
            if area is None:
                print("入力中止")
                return
            try:
                validate_floor_area(1, area)
                break
            except ValueError as e:
                print(e)
        for floor in building.floor_areas.keys():
            building.floor_areas[floor] = area
        try:
            self._service.set_building(building)
        except ValueError as e:
            print(e)
            return
        print("\n床面積を一括更新しました。")

    def input_individual_floor_area(self) -> None:
        print("=" * 45)
        print("床面積個別入力")
        print("=" * 45)
        building = self._service.building
        if building is None:
            print("建物情報が登録されていません。")
            return
        print(f"建物名称：{building.name}")
        print(f"階数：{building.floor_count}階")

        while True:
            floor = self.input_int(
                "変更する階番号："
            )
            if floor is None:
                print("入力中止")
                return
            if floor not in building.floor_areas:
                print("存在しない階番号です。")
            else:
                break
        print(
            f"現在の床面積："
            f"{building.floor_areas[floor]:,.2f}㎡"
        )
        while True:
            area = self.input_decimal(
                "変更後の床面積（㎡）："
            )
            if area is None:
                print("入力中止")
                return
            try:
                validate_floor_area(floor, area)
                break
            except ValueError as e:
                print(e)
        building.floor_areas[floor] = area
        try:
            self._service.set_building(building)
        except ValueError as e:
            print(e)
            return
        print("\n床面積を更新しました。")

    def show_building_info(self) -> None:
        print("=" * 45)
        print("建物情報")
        print("=" * 45)
        building = self._service.building
        if building is None:
            print("建物情報が登録されていません。")
            return
        print(f"\n建物名称：{building.name}")
        print(f"階数：{building.floor_count}階")
        print("\n【各階の床面積】")
        for floor, area in sorted(
            building.floor_areas.items()
        ):
            print(f"{floor:>3}階：{area:>13,.2f} ㎡")
        total_area = self._service.get_total_area()
        print("-" * 45)
        print(f"延べ床面積：{total_area:,.2f} ㎡")
        print("=" * 45)

    def show_settings_menu(self) -> None:
        print("=" * 45)
        print("数量係数・単価等の設定")
        print("=" * 45)
        print("\n[1] 現在の設定値表示")
        print("[2] 数量係数変更")
        print("[3] 単価変更")
        print("[4] 諸経費率変更")
        print("[5] 消費税率変更")
        print("[0] 戻る\n")
        print("-" * 45)

    def run_settings_menu(self) -> None:
        while True:
            self.show_settings_menu()
            choice = input(
                "メニューを選択してください："
            ).strip()

            if choice == "1":
                self.show_settings()
            elif choice == "2":
                self.change_coefficients()
            elif choice == "3":
                self.change_unit_prices()
            elif choice == "4":
                self.change_overhead_rate()
            elif choice == "5":
                self.change_tax_rate()
            elif choice == "0":
                print("\nメインメニューへ戻ります")
                break
            else:
                print("無効なメニュー番号です。")

    def show_settings(self) -> None:
        coefficients = self._service.coefficients
        prices = self._service.prices
        rates = self._service.rates

        print("=" * 45)
        print("現在の設定値")
        print("=" * 45)
        print("\n【数量係数】")
        print(f"コンクリート：{coefficients.concrete:f} m³/㎡")
        print(f"鉄筋       ：{coefficients.rebar:f} kg/m³")
        print(f"型枠       ：{coefficients.formwork:f} ㎡/㎡")
        print("\n【複合単価】")
        print(f"コンクリート：{prices.concrete:,f} 円/m³")
        print(f"鉄筋       ：{prices.rebar:,f} 円/t")
        print(f"型枠       ：{prices.formwork:,f} 円/㎡")
        print("\n【諸経費・税率】")
        print(f"諸経費率    ：{rates.overhead_rate:f} %")
        print(f"消費税率    ：{rates.tax_rate:f} %")
        self.show_setting_basis()
        print("=" * 45)

    def show_setting_basis(self) -> None:
        print("\n【設定根拠】")
        print(COEFFICIENT_BASIS)
        print(UNIT_PRICE_BASIS)
        print(UNIT_PRICE_SCOPE)
        print(OVERHEAD_RATE_BASIS)
        print("初期設定値は利用者が変更できます。")

    def input_validated_decimal(
        self,
        prompt: str,
        field_name: str,
        min_value: Decimal,
        max_value: Decimal,
        max_places: int
    ) -> Decimal | None:

        while True:
            value = self.input_decimal(prompt)
            if value is None:
                return None
            try:
                validate_decimal_range(
                    value,
                    field_name,
                    min_value,
                    max_value
                )
                validate_decimal_places(
                    value,
                    field_name,
                    max_places
                )
                return value
            except ValueError as e:
                print(e)

    def change_coefficients(self) -> None:
        print("=" * 45)
        print("数量係数変更")
        print("=" * 45)
        print("※ cancel と入力すると変更を中止できます。")
        coefficients = self._service.coefficients
        fields = [
            ("concrete", "コンクリート係数", "m³/㎡"),
            ("rebar", "鉄筋係数", "kg/m³"),
            ("formwork", "型枠係数", "㎡/㎡")
        ]

        for attr, label, unit in fields:
            current = getattr(coefficients, attr)
            print(f"\n現在の{label}：{current:f} {unit}")
            value = self.input_validated_decimal(
                f"変更後の{label}（{unit}）：",
                label,
                Decimal("0.0001"),
                Decimal("10000"),
                4
            )
            if value is None:
                print("変更中止")
                return
            setattr(coefficients, attr, value)
            try:
                self._service.set_coefficients(coefficients)
            except ValueError as e:
                print(e)
                return
            print(f"{label}を更新しました。")
        print("\n数量係数の変更が完了しました。")

    def change_unit_prices(self) -> None:
        print("=" * 45)
        print("単価変更")
        print("=" * 45)
        print("※ cancel と入力すると変更を中止できます。")
        prices = self._service.prices
        fields = [
            ("concrete", "コンクリート単価", "円/m³"),
            ("rebar", "鉄筋単価", "円/t"),
            ("formwork", "型枠単価", "円/㎡")
        ]

        for attr, label, unit in fields:
            current = getattr(prices, attr)
            print(f"\n現在の{label}：{current:,f} {unit}")
            value = self.input_validated_decimal(
                f"変更後の{label}（{unit}）：",
                label,
                Decimal("0.01"),
                Decimal("100000000"),
                2
            )
            if value is None:
                print("変更中止")
                return
            setattr(prices, attr, value)
            try:
                self._service.set_unit_prices(prices)
            except ValueError as e:
                print(e)
                return
            print(f"{label}を更新しました。")
        print("\n単価の変更が完了しました。")

    def change_overhead_rate(self) -> None:
        print("=" * 45)
        print("諸経費率変更")
        print("=" * 45)
        rates = self._service.rates
        print(f"現在の諸経費率：{rates.overhead_rate:f}%")
        value = self.input_validated_decimal(
            "変更後の諸経費率（%）：",
            "諸経費率",
            Decimal("0"),
            Decimal("100"),
            2
        )
        if value is None:
            print("変更中止")
            return
        rates.overhead_rate = value
        try:
            self._service.set_cost_rates(rates)
        except ValueError as e:
            print(e)
            return
        print("諸経費率を更新しました。")

    def change_tax_rate(self) -> None:
        print("=" * 45)
        print("消費税率変更")
        print("=" * 45)
        rates = self._service.rates
        print(f"現在の消費税率：{rates.tax_rate:f}%")
        value = self.input_validated_decimal(
            "変更後の消費税率（%）：",
            "消費税率",
            Decimal("0"),
            Decimal("100"),
            2
        )
        if value is None:
            print("変更中止")
            return
        rates.tax_rate = value
        try:
            self._service.set_cost_rates(rates)
        except ValueError as e:
            print(e)
            return
        print("消費税率を更新しました。")

    def execute_calculation(self) -> None:
        print("=" * 45)
        print("概算数量・工事費の計算")
        print("=" * 45)

        try:
            self._service.calculate()

        except Exception as e:
            print(f"計算に失敗しました：{e}")
            return

        print("\n計算が完了しました。")
        print(f"現在の状態：{self._service.status.value}")

        self.show_calculation_result()

    def show_calculation_result(self) -> None:
        print("=" * 45)
        print("概算数量・工事費 計算結果")
        print("=" * 45)

        if self._service.status == CalculationStatus.NOT_CALCULATED:
            print("まだ計算されていません。")
            print("先に計算を実行してください。")
            return

        if self._service.status == CalculationStatus.RECALCULATION_REQUIRED:
            print("計算条件が変更されています。")
            print("再計算を実行してください。")
            return

        result = self._service.result
        building = self._service.building
        coefficients = self._service.coefficients
        prices = self._service.prices
        rates = self._service.rates

        if result is None or building is None:
            print("計算結果を取得できませんでした。")
            return

        print("\n【建物情報】")
        print(f"建物名称：{building.name}")
        print(f"階数：{building.floor_count}階")
        print(f"延べ床面積：{result.total_area:,.2f} ㎡")

        print("\n【数量係数】")
        print(f"コンクリート：{coefficients.concrete:f} m³/㎡")
        print(f"鉄筋　　　　：{coefficients.rebar:f} kg/m³")
        print(f"型枠　　　　：{coefficients.formwork:f} ㎡/㎡")

        print("\n【複合単価】")
        print(f"コンクリート：{prices.concrete:,f} 円/m³")
        print(f"鉄筋　　　　：{prices.rebar:,f} 円/t")
        print(f"型枠　　　　：{prices.formwork:,f} 円/㎡")

        print("\n【概算数量】")

        concrete_display = result.concrete_volume.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        rebar_display = result.rebar_weight.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        formwork_display = result.formwork_area.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        print(f"コンクリート：{concrete_display:>15,.2f} m³")
        print(f"鉄筋　　　　：{rebar_display:>15,.2f} t")
        print(f"型枠　　　　：{formwork_display:>15,.2f} ㎡")

        print("\n【概算工事費】")
        print(f"コンクリート：{result.concrete_cost:>15,.0f} 円")
        print(f"鉄筋　　　　：{result.rebar_cost:>15,.0f} 円")
        print(f"型枠　　　　：{result.formwork_cost:>15,.0f} 円")

        print("-" * 45)
        print(f"直接工事費：{result.direct_cost:,.0f} 円")
        print(
            f"諸経費（{rates.overhead_rate:f}%）："
            f"{result.overhead_cost:,.0f} 円"
        )
        print(f"税抜工事費：{result.subtotal:,.0f} 円")
        print(
            f"消費税（{rates.tax_rate:f}%）："
            f"{result.tax_amount:,.0f} 円"
        )
        print("=" * 45)
        print(f"税込工事費：{result.total_cost:,.0f} 円")
        print("=" * 45)
        print(
            f"\n面積当たり直接工事費："
            f"{result.cost_per_area:,.0f} 円/㎡"
        )
        print("\n【計算根拠】")
        print("コンクリート数量＝延べ床面積×係数")
        print("鉄筋数量＝コンクリート数量×係数÷1000")
        print("型枠数量＝延べ床面積×係数")
        print("各工事費＝数量×複合単価")
        print("諸経費＝直接工事費×諸経費率÷100")
        print("消費税＝税抜工事費×消費税率÷100")
        print("面積当たり直接工事費＝直接工事費÷延べ床面積")

        self.show_setting_basis()

        print("\n【評価指標】")
        print(PRIMARY_COST_BASIS)
        print(SUPPLEMENTARY_COST_BASIS)

        print("\n【算定範囲・注意事項】")
        print(f"算定対象：{ESTIMATE_SCOPE}")
        print(EXCLUDED_SCOPE)
        print(ESTIMATE_NOTICE)

    def export_excel(self) -> None:
        print("=" * 45)
        print("Excel出力")
        print("=" * 45)

        if not self._service.can_export_excel():
            if self._service.status == CalculationStatus.NOT_CALCULATED:
                print("まだ計算されていません。")
                print("先に計算を実行してください。")
            elif self._service.status == CalculationStatus.RECALCULATION_REQUIRED:
                print("計算条件が変更されています。")
                print("再計算を実行してください。")
            else:
                print("Excel出力に必要な情報が不足しています。")
            return
        while True:

            path_text = self.input_text(
                "保存先を入力してください（cancelで中止）："
            )

            if path_text is None:
                print("Excel出力を中止しました。")
                return

            try:
                path = Path(path_text).expanduser().absolute()
            except (OSError, ValueError, RuntimeError) as e:
                print(f"保存先が不正です：{e}")
                continue

            try:
                if path.suffix.lower() != ".xlsx":
                    print("拡張子は.xlsxを指定してください。")
                    continue

                if not path.parent.is_dir():
                    print("保存先フォルダが存在しません。")
                    continue

                if path.is_symlink():
                    print("シンボリックリンクは保存先に指定できません。")
                    continue

                if path.exists() and not path.is_file():
                    print("保存先にファイル以外が存在します。")
                    continue

                overwrite = False
                original_stat: os.stat_result | None = None

                if path.exists():
                    original_stat = path.stat()

                    if not self.input_yes_no(
                        "同名のファイルが存在します。"
                        "上書きしますか？（y/n）："
                    ):
                        print("Excel出力を中止しました。")
                        return

                    overwrite = True

                self._service.export_excel(
                    path,
                    overwrite=overwrite,
                    expected_stat=original_stat
                )

            except ExcelPrecisionError as e:
                print(f"Excel出力に失敗しました：{e}")
                print("Excelで扱える数値精度を超えている可能性があります。")
                print("入力値や計算条件を見直してください。")
                return

            except PermissionError:
                print(
                    "保存できませんでした。"
                    "Excelファイルが開いていないか、"
                    "書き込み権限があるか確認してください。"
                )
                continue

            except (OSError, ValueError) as e:
                print(f"Excel出力に失敗しました：{e}")
                continue

            print("Excel出力が完了しました。")
            print(f"保存先：{path}")
            return
