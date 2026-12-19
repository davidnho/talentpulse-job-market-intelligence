"""Smoke tests for the TalentPulse Python environment."""


def test_core_data_stack_imports():
    import duckdb
    import numpy
    import pandas

    assert duckdb.__version__
    assert numpy.__version__
    assert pandas.__version__


def test_duckdb_in_memory_query():
    import duckdb

    with duckdb.connect(database=":memory:") as connection:
        result = connection.execute("SELECT 1 AS value").fetchone()

    assert result == (1,)
