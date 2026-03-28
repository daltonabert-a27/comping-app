from app.services.comp_engine import find_comps


def test_find_comps_by_price_closeness():
    base = {"price": 150}
    candidates = [
        {"id": 1, "price": 149},
        {"id": 2, "price": 200},
        {"id": 3, "price": 151},
        {"id": 4, "price": 100},
    ]
    results = find_comps(base, candidates, max_results=3)
    # Closest by absolute difference should be ids 1 and 3 first
    assert [c["id"] for c in results][:2] == [1, 3]
    assert len(results) == 3
