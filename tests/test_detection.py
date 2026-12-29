from app.detection import find_matches


def test_detects_aadhaar():
    matches = find_matches("mera aadhaar 2341 5678 9012 hai")
    assert [match.entity for match in matches] == ["aadhaar"]


def test_detects_pan():
    matches = find_matches("mera PAN ABCDE1234F hai")
    assert [match.entity for match in matches] == ["pan"]


def test_detects_upi():
    matches = find_matches("payment karo nishita@okaxis")
    assert [match.entity for match in matches] == ["upi"]


def test_detects_phone():
    matches = find_matches("phone 9876543210 ya +91 98765 43210")
    assert [match.entity for match in matches] == ["phone", "phone"]


def test_ignores_normal_text():
    assert find_matches("aaj mausam achha hai") == []


def test_finds_formatted_phone_number():
    matches = find_matches("call +91 98765 43210")
    assert len(matches) == 1
    assert matches[0].entity == "phone"
    assert matches[0].start == 5
    assert matches[0].end == 20


def test_preserves_entity_offsets_in_hinglish():
    text = "please mera PAN ABCDE1234F hata do"
    match = find_matches(text)[0]
    assert text[match.start:match.end] == "ABCDE1234F"


def test_rejects_embedded_pan_like_substring():
    assert find_matches("prefixABCDE1234Fsuffix") == []


def test_detects_lowercase_pan():
    matches = find_matches("pan abcde1234f mila")
    assert [match.entity for match in matches] == ["pan"]


def test_does_not_classify_regular_email_as_upi():
    assert find_matches("email nishita@example.com bhejo") == []


def test_detects_known_upi_suffix_case_insensitively():
    matches = find_matches("payment User.Name@OKAXIS pe bhejo")
    assert [match.entity for match in matches] == ["upi"]
