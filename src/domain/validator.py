from decimal import Decimal
from dataclasses import fields
from src.domain.models import (
    BuildingInfo,
    QuantityCoefficients,
    UnitPrices,
    CostRates,
    EstimateResult
)

def validate_decimal(
    value: Decimal,
    field_name: str
) -> None:
      # ① データ型の検証
    if not isinstance(value, Decimal):
        raise ValueError(f"{field_name}はDecimal型で入力してください")
    # ② 有限値の検証
    if not value.is_finite():
        raise ValueError(f"{field_name}は有限値で入力してください")


# データが有効な数値かの検証
def validate_decimal_range(
    value: Decimal,
    field_name: str,
    min_value: Decimal,
    max_value: Decimal
) -> None:
    # ① 共通検証関数を呼び出す
    validate_decimal(value, field_name)
    # ③ 最小値の検証
    if value < min_value:
        raise ValueError(f"{field_name}は{min_value}以上の値を入力してください")
    # ④ 最大値の検証
    if value > max_value:
        raise ValueError(f"{field_name}は{max_value}以下の値を入力してください")


def validate_decimal_places(
    value: Decimal,
    field_name: str,
    max_places: int
) -> None:
    # ① 共通検証関数を呼び出す
    validate_decimal(value, field_name)
    
    # ③ 少数桁の検証
    if value.as_tuple().exponent < -max_places:
        raise ValueError(f"{field_name}は小数点以下{max_places}桁以内で入力してください")

def validate_floor_count(floor_count: int) -> None:
    if type(floor_count) is not int:
        raise ValueError("階数は整数で入力してください。")
    if floor_count < 1:
        raise ValueError("階数は1以上で入力してください。")
    if floor_count > 100:
        raise ValueError("階数は100以下で入力してください。")

def validate_building_info(building: BuildingInfo) -> None:
    if not isinstance(building, BuildingInfo):
        raise ValueError("BuildingInfo型で入力してください")
    if not isinstance(building.name, str):
        raise ValueError("建物名称はstr型で入力してください")
    if not building.name.strip():
        raise ValueError("建物名称を空白にすることはできません")
    if not isinstance(building.floor_areas, dict):
        raise ValueError("床面積はdict型で入力してください")
    floors = building.floor_count
    validate_floor_count(floors)

    for floor in building.floor_areas.keys():
        if type(floor) is not int:
            raise ValueError("階番号は整数で入力してください")
    expected_floors = set(range(1, floors + 1))
    actual_floors = set(building.floor_areas.keys())

    if expected_floors != actual_floors:
        raise ValueError("階番号は1階から連続して入力してください")

    for floor, area in building.floor_areas.items():
        validate_floor_area(floor, area)
def validate_floor_area(floor: int, area: Decimal) -> None:
    validate_decimal_range(
        area,
        f"{floor}階の床面積",
        Decimal("0.01"),
        Decimal("1000000")
    )
    validate_decimal_places(
        area,
        f"{floor}階の床面積",
        2
    )
    
def validate_quantity_coefficients(
    coefficients: QuantityCoefficients
) -> None:
    # ① インスタンスの型検証
    if not isinstance(coefficients, QuantityCoefficients):
        raise ValueError("数量係数はQuantityCoefficients型で指定してください")

    # ② コンクリート係数の検証
    validate_decimal_range(
        coefficients.concrete,
        "コンクリート係数",
        Decimal("0.0001"),
        Decimal("10000")
    )
    validate_decimal_places(
        coefficients.concrete,
        "コンクリート係数",
        4
    )
    # ③ 鉄筋係数の検証
    validate_decimal_range(
        coefficients.rebar,
        "鉄筋係数",
        Decimal("0.0001"),
        Decimal("10000")
    )
    validate_decimal_places(
        coefficients.rebar,
        "鉄筋係数",
        4
    )
    # ④ 型枠係数の検証
    validate_decimal_range(
        coefficients.formwork,
        "型枠係数",
        Decimal("0.0001"),
        Decimal("10000")
    )
    validate_decimal_places(
        coefficients.formwork,
        "型枠係数",
        4
    )


def validate_unit_prices(
    prices: UnitPrices
) -> None:
    # ① インスタンスの型検証
    if not isinstance(prices, UnitPrices):
        raise ValueError("工事単価はUnitPrices型で指定してください")
    # ② コンクリート単価の検証
    validate_decimal_range(
        prices.concrete,
        "コンクリート単価",
        Decimal("0.01"),
        Decimal("100000000")
    )
    validate_decimal_places(
        prices.concrete,
        "コンクリート単価",
        2
    )
    # ③ 鉄筋単価の検証
    validate_decimal_range(
        prices.rebar,
        "鉄筋単価",
        Decimal("0.01"),
        Decimal("100000000")
    )
    validate_decimal_places(
        prices.rebar,
        "鉄筋単価",
        2
    )
    # ④ 型枠単価の検証
    validate_decimal_range(
        prices.formwork,
        "型枠単価",
        Decimal("0.01"),
        Decimal("100000000")
    )
    validate_decimal_places(
        prices.formwork,
        "型枠単価",
        2
    )

def validate_cost_rates(
    rates: CostRates
) -> None:
    # ① インスタンスの型検証
    if not isinstance(rates, CostRates):
        raise ValueError("経費率はCostRates型で指定してください")
    # ② 諸経費率の検証
    validate_decimal_range(
        rates.overhead_rate,
        "諸経費率",
        Decimal("0"),
        Decimal("100")
    )
    validate_decimal_places(
        rates.overhead_rate,
        "諸経費率",
        2
    )
    # ③ 消費税率の検証
    validate_decimal_range(
        rates.tax_rate,
        "消費税率",
        Decimal("0"),
        Decimal("100")
    )
    validate_decimal_places(
        rates.tax_rate,
        "消費税率",
        2
    )


def validate_estimate_inputs(
    building: BuildingInfo,
    coefficients: QuantityCoefficients,
    prices: UnitPrices,
    rates: CostRates
) -> None:
    # ① 建物情報の検証
    validate_building_info(building)
    # ② 数量係数の検証
    validate_quantity_coefficients(coefficients)
    # ③ 工事単価の検証
    validate_unit_prices(prices)
    # ④ 経費率の検証
    validate_cost_rates(rates)

# 計算結果の有限性検証
def validate_estimate_result(
    result: EstimateResult
) -> None:

    for field in fields(result):
        value = getattr(result, field.name)

        if not isinstance(value, Decimal):
            raise ValueError(
                f"計算結果の{field.name}がDecimal型ではありません。"
            )

        if not value.is_finite():
            raise ValueError(
                f"計算結果の{field.name}が有限値ではありません。"
            )