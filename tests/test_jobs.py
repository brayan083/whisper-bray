from jobs import is_valid_job_id


def test_valid_job_id():
    assert is_valid_job_id("a1a9767bbb6b4ba3abc4bd8b57dba033") is True


def test_invalid_job_id_empty():
    assert is_valid_job_id("") is False


def test_invalid_job_id_path_traversal():
    assert is_valid_job_id("../etc/passwd") is False
    assert is_valid_job_id("../../secret") is False


def test_invalid_job_id_wrong_length():
    assert is_valid_job_id("abc123") is False
    assert is_valid_job_id("a" * 31) is False
    assert is_valid_job_id("a" * 33) is False


def test_invalid_job_id_non_hex():
    assert is_valid_job_id("g" * 32) is False
    assert is_valid_job_id("A1A9767BBB6B4BA3ABC4BD8B57DBA033") is False  # uppercase
