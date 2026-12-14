from decimal import Decimal
from src.domain.models import(
    QuantityCoefficients,
    UnitPrices,
    CostRates
)

SYSTEM_VERSION = "1.0"

STRUCTURE_TYPE = "RC造"

ESTIMATE_SCOPE = (
    "地上RC構造躯体工事"
    "（コンクリート・鉄筋・型枠）"
)

EXCLUDED_SCOPE = (
    "基礎・杭・仕上げ・設備工事等は対象外"
)

COEFFICIENT_BASIS = (
    "初期数量係数は国土交通省の営繕工事積算"
    "チェックマニュアル等を参考に設定した暫定値です。"
)

UNIT_PRICE_BASIS = (
    "初期複合単価は開発者が独自に設定した概算用仮定値です。"
    "地域別実勢価格は未検証です。"
)

UNIT_PRICE_SCOPE = (
    "複合単価は材料費・労務費・施工費等を含む想定です。"
)

OVERHEAD_RATE_BASIS = (
    "諸経費率の初期値0%は仕様上の設定値です。"
    "変更後の値は利用者設定値として扱います。"
)

PRIMARY_COST_BASIS = (
    "主要評価指標：構造躯体直接工事費・面積当たり直接工事費"
    "（諸経費・消費税を含まない）"
)

SUPPLEMENTARY_COST_BASIS = (
    "補助的金額情報：諸経費・税抜合計・消費税・税込合計"
)

ESTIMATE_NOTICE = (
    "本結果は概算値であり、建築工事全体の工事費や"
    "実際の工事費を保証するものではありません。"
)


def create_default_coefficients() -> QuantityCoefficients:
    return QuantityCoefficients(
        Decimal("0.6"),
        Decimal("150"),
        Decimal("3.5")
        )


def create_default_unit_prices() -> UnitPrices:
    return UnitPrices(Decimal("35000"),
        Decimal("300000"),
        Decimal("17000")
        )


def create_default_cost_rates() -> CostRates:
    return CostRates(Decimal("0"),
        Decimal("10")
        )

if __name__ == "__main__":
    coefficients = create_default_coefficients()
    prices = create_default_unit_prices()
    rates = create_default_cost_rates()

    print(coefficients)
    print(prices)
    print(rates)

    # インスタンスの独立性を確認
    a = create_default_coefficients()
    b = create_default_coefficients()

    a.concrete = Decimal("0.8")

    print(f"a：{a.concrete}")
    print(f"b：{b.concrete}")
    print(f"初期値：{create_default_coefficients().concrete}")
    print(f"同一インスタンス：{a is b}")