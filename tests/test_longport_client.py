import math

from src.longport_client import LongPortAdapter, get_stock_quotes


class FakeQuote:
    def __init__(self, symbol: str, last_done: float, prev_close: float, turnover: float):
        self.symbol = symbol
        self.last_done = last_done
        self.prev_close = prev_close
        self.turnover = turnover

    def to_dict(self):
        return {
            "symbol": self.symbol,
            "last_done": self.last_done,
            "prev_close": self.prev_close,
            "turnover": self.turnover,
        }


class FakeQuoteResponse:
    def __init__(self, quotes):
        self.quotes = quotes


class FakeQuoteContext:
    def quote(self, symbols):
        quotes = []
        for idx, symbol in enumerate(symbols, start=1):
            last_done = float(idx * 10)
            prev_close = float(idx * 9)
            turnover = float(idx * 1000)
            quotes.append(FakeQuote(symbol, last_done, prev_close, turnover))
        return FakeQuoteResponse(quotes)


def test_get_stock_quotes_with_container_response():
    client = LongPortAdapter(FakeQuoteContext())
    rows = get_stock_quotes(["AAA.US", "BBB.US"], client)

    assert [row["symbol"] for row in rows] == ["AAA.US", "BBB.US"]
    assert rows[0]["last_done"] == 10.0
    assert rows[0]["prev_close"] == 9.0
    assert math.isclose(rows[0]["change_rate"], (10.0 - 9.0) / 9.0 * 100.0)
    assert rows[1]["turnover"] == 2000.0
