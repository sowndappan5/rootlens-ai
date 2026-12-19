from rootlens.ingestion.parser import ingest_text


def test_json_ingestion_normalizes_timestamp_and_severity():
    events, issues = ingest_text(
        '[{"timestamp":"2026-01-01T00:00:00Z","service_name":"payment","severity":"error","message":"timeout"}]'
    )
    assert not issues
    assert len(events) == 1
    assert events[0].severity == "ERROR"
    assert events[0].timestamp.tzinfo is not None


def test_plain_text_ingestion_and_invalid_record():
    events, issues = ingest_text(
        "2026-01-01T00:00:00Z ERROR database pool exhausted\nmalformed"
    )
    assert len(events) == 1
    assert issues and issues[0].code == "invalid_record"


def test_empty_input_is_reported():
    events, issues = ingest_text("  ")
    assert events == []
    assert issues[0].code == "empty_input"


def test_extreme_timestamp_and_excessive_json_nesting_are_reported():
    nested = '{"outer":' + "[" * 20000 + "0" + "]" * 20000 + "}"
    _, nesting_issues = ingest_text(nested)
    _, timestamp_issues = ingest_text(
        '[{"timestamp":1e100,"service_name":"worker","message":"event"}]'
    )
    assert nesting_issues[0].code == "nesting_limit"
    assert timestamp_issues[0].code == "invalid_record"


def test_brackets_inside_json_strings_do_not_count_as_nesting():
    message = "[" * 300
    events, issues = ingest_text(
        '{"timestamp":"2026-01-01T00:00:00Z","service_name":"worker","message":"'
        + message
        + '"}'
    )
    assert not issues
    assert events[0].message == message
