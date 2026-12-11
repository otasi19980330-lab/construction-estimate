from decimal import Decimal, ROUND_HALF_UP
from src.domain.models import (
    BuildingInfo,
    QuantityCoefficients,
    UnitPrices,
    CostRates,
    EstimateResult,
)


# 延べ床面積を求める関数
def calculate_total_area(building: BuildingInfo) -> Decimal:
    result = sum(building.floor_areas.values(), Decimal("0"))
    return result


# コンクリート量の計算用関数
def calculate_concrete_volume(
    total_area: Decimal,
    coefficient: Decimal,
) -> Decimal:
    result = total_area * coefficient
    return result


# 鉄筋量の計算用関数
def calculate_rebar_weight(
    concrete_volume: Decimal,
    coefficient: Decimal,
) -> Decimal:
    result = concrete_volume * coefficient / Decimal("1e3")
    return result   


# 型枠量の計算用関数
def calculate_formwork_area(
    total_area: Decimal,
    coefficient: Decimal,
) -> Decimal:
    result = total_area * coefficient
    return result   


# 丸め関数
def round_currency(value: Decimal) -> Decimal:
    return value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


# 各工事費を計算する関数
def calculate_item_cost(
    quantity: Decimal,
    unit_price: Decimal,
) -> Decimal:
    result = quantity * unit_price
    return round_currency(result)


# 直接工事費を計算する関数
def calculate_direct_cost(
    concrete_cost: Decimal,
    rebar_cost: Decimal,
    formwork_cost: Decimal,
) -> Decimal:
    result = concrete_cost + rebar_cost + formwork_cost
    return result


# 諸経費を計算する関数
def calculate_overhead_cost(
    direct_cost: Decimal,
    overhead_rate: Decimal,
) -> Decimal:
    result = direct_cost * overhead_rate / Decimal("100")
    return round_currency(result)

# 税抜工事費を計算する関数
def calculate_subtotal(
    direct_cost: Decimal,
    overhead_cost: Decimal,
) -> Decimal:
    result = direct_cost + overhead_cost
    return result


# 消費税額を計算する関数
def calculate_tax_amount(
    subtotal: Decimal,
    tax_rate: Decimal,
) -> Decimal:
    result = subtotal * tax_rate / Decimal("100")
    return round_currency(result)


# 税込工事費を計算する関数
def calculate_total_cost(
    subtotal: Decimal,
    tax_amount: Decimal,
) -> Decimal:
    result = subtotal + tax_amount
    return result


# 面積当たり工事費を計算する関数
def calculate_cost_per_area(
    direct_cost: Decimal,
    total_area: Decimal,
) -> Decimal:
    result = direct_cost / total_area
    return round_currency(result)


def calculate_estimate(
    building: BuildingInfo,
    coefficients: QuantityCoefficients,
    prices: UnitPrices,
    rates: CostRates,
) -> EstimateResult:
    total_area = calculate_total_area(building)
    concrete_volume = calculate_concrete_volume(
        total_area, coefficients.concrete
    )
    rebar_weight = calculate_rebar_weight(
        concrete_volume, coefficients.rebar
    )
    formwork_area = calculate_formwork_area(
        total_area, coefficients.formwork
    )
    concrete_cost = calculate_item_cost(
        concrete_volume, prices.concrete
    )
    rebar_cost = calculate_item_cost(
        rebar_weight, prices.rebar
    )
    formwork_cost = calculate_item_cost(
        formwork_area, prices.formwork
    )
    direct_cost = calculate_direct_cost(
        concrete_cost, rebar_cost, formwork_cost
    )
    overhead_cost = calculate_overhead_cost(
        direct_cost, rates.overhead_rate
    )
    # 税抜工事費を計算
    subtotal = calculate_subtotal(
        direct_cost, overhead_cost
    )
    # 消費税額を計算
    tax_amount = calculate_tax_amount(
        subtotal, rates.tax_rate
    )
    # 税込工事費を計算
    total_cost = calculate_total_cost(
        subtotal, tax_amount
    )
    # 面積当たり工事費を計算
    cost_per_area = calculate_cost_per_area(
        direct_cost, total_area
    )
    return EstimateResult(
        total_area=total_area,
        concrete_volume=concrete_volume,
        rebar_weight=rebar_weight,
        formwork_area=formwork_area,
        concrete_cost=concrete_cost,
        rebar_cost=rebar_cost,
        formwork_cost=formwork_cost,
        direct_cost=direct_cost,
        overhead_cost=overhead_cost,
        subtotal=subtotal,
        tax_amount=tax_amount,
        total_cost=total_cost,
        cost_per_area=cost_per_area,
    )


if __name__ == "__main__":
    from src.domain.defaults import (
        create_default_coefficients,
        create_default_unit_prices,
        create_default_cost_rates,
    )

    building = BuildingInfo(
        name="サンプルビル",
        floor_areas={
            1: Decimal("250.5"),
            2: Decimal("200.0"),
            3: Decimal("180.5"),
        },
    )

    coefficients = create_default_coefficients()
    prices = create_default_unit_prices()
    rates = create_default_cost_rates()

    rates.overhead_rate = Decimal("5")

    result = calculate_estimate(
        building,
        coefficients,
        prices,
        rates,
    )

    print("【数量計算結果】")
    print(f"延べ床面積：{result.total_area:,.2f}㎡")
    print(f"コンクリート数量：{result.concrete_volume:,.2f}m³")
    print(f"鉄筋数量：{result.rebar_weight:,.2f}t")
    print(f"型枠数量：{result.formwork_area:,.2f}㎡")

    print("\n【工事費】")
    print(f"コンクリート工事費：{result.concrete_cost:,.0f}円")
    print(f"鉄筋工事費：{result.rebar_cost:,.0f}円")
    print(f"型枠工事費：{result.formwork_cost:,.0f}円")
    print(f"直接工事費：{result.direct_cost:,.0f}円")

    print("\n【概算工事費】")
    print(f"諸経費：{result.overhead_cost:,.0f}円")
    print(f"税抜工事費：{result.subtotal:,.0f}円")
    print(f"消費税額：{result.tax_amount:,.0f}円")
    print(f"税込工事費：{result.total_cost:,.0f}円")
    print(f"面積当たり工事費：{result.cost_per_area:,.0f}円/㎡")

    print("\n【戻り値の型】")
    print(type(result))

    print("\n【丸め処理確認】")
    print(round_currency(Decimal("100.4")))
    print(round_currency(Decimal("100.5")))
    print(round_currency(Decimal("100.6")))