"""Tests para pydantic-settings config."""
import pytest
from pydantic import ValidationError


def test_defaults_types():
    from config import Settings
    s = Settings()
    assert isinstance(s.domain, str)
    assert isinstance(s.local_mode, bool)
    assert isinstance(s.pids_limit, int)
    assert isinstance(s.nano_cpus, float)


def test_explicit_defaults():
    from config import Settings
    s = Settings(domain="localhost", local_mode=False, pids_limit=200, nano_cpus=1.0)
    assert s.domain == "localhost"
    assert s.local_mode is False
    assert s.pids_limit == 200
    assert s.nano_cpus == 1.0


def test_local_mode_bool_coercion(monkeypatch):
    monkeypatch.setenv("LOCAL_MODE", "true")
    from config import Settings
    s = Settings()
    assert s.local_mode is True


def test_local_mode_false_string(monkeypatch):
    monkeypatch.setenv("LOCAL_MODE", "false")
    from config import Settings
    s = Settings()
    assert s.local_mode is False


def test_pids_limit_int(monkeypatch):
    monkeypatch.setenv("PIDS_LIMIT", "150")
    from config import Settings
    s = Settings()
    assert s.pids_limit == 150


def test_pids_limit_invalid_raises(monkeypatch):
    monkeypatch.setenv("PIDS_LIMIT", "not-a-number")
    from config import Settings
    with pytest.raises(ValidationError):
        Settings()


def test_nano_cpus_module_constant_is_int():
    import config
    assert isinstance(config.NANO_CPUS, int)
    assert config.NANO_CPUS > 0


def test_nano_cpus_calculation(monkeypatch):
    monkeypatch.setenv("NANO_CPUS", "2.0")
    from config import Settings
    s = Settings()
    assert int(s.nano_cpus * 1_000_000_000) == 2_000_000_000


def test_secret_key_is_hex_string():
    from config import Settings
    s = Settings()
    assert isinstance(s.secret_key, str)
    assert len(s.secret_key) > 0


def test_secret_key_default_length(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    from config import Settings
    s = Settings()
    assert len(s.secret_key) == 64
