from tools.detours import split_gaps


def test_detour_ranges():
    new = set("abc")
    assert list(split_gaps("abXXcX",new)) == [(0,2),(4,5)]
    assert list(split_gaps("XXabc",new)) == [(2,5)]
    assert list(split_gaps("XabcY",new)) == [(1,4)]
    assert list(split_gaps("XabYc",new)) == [(1,3),(4,5)]
    assert list(split_gaps("XY",new)) == []
