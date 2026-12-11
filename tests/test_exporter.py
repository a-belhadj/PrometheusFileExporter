import os

import pytest
from prometheus_client import CollectorRegistry

from src.app_metrics import AppMetrics
from src.drivers import DriverLocal


def write_config(tmp_path, text):
    path = tmp_path / "config.yml"
    path.write_text(text)
    return str(path)


def make_app(tmp_path, text):
    return AppMetrics(write_config(tmp_path, text), scrap_interval_seconds=1, registry=CollectorRegistry())


def test_driver_local_empty_dir(tmp_path):
    metrics = DriverLocal({"path": str(tmp_path / "*.gz")}).get_metrics()
    assert metrics == {"backup_count": 0, "latest_backup_size": 0, "latest_backup_timestamp": 0}


def test_driver_local_picks_latest_file(tmp_path):
    old, new = tmp_path / "old.gz", tmp_path / "new.gz"
    old.write_text("old file")
    new.write_text("new")
    os.utime(old, (1000, 1000))
    os.utime(new, (2000, 2000))
    (tmp_path / "ignored.txt").write_text("x")

    metrics = DriverLocal({"path": str(tmp_path / "*.gz")}).get_metrics()
    assert metrics == {"backup_count": 2, "latest_backup_size": 3, "latest_backup_timestamp": 2000}


def test_fetch_sets_metrics_with_labels(tmp_path):
    (tmp_path / "a.gz").write_text("abc")
    app = make_app(tmp_path, f"""
extra_labels_definition:
  foo: default
services:
  s1:
    driver: {{name: DriverLocal, config: {{path: "{tmp_path}/*.gz"}}}}
    extra_labels: {{foo: bar}}
""")
    app.fetch()
    assert app.registry.get_sample_value("file_stat_count", {"service": "s1", "foo": "bar"}) == 1
    assert app.registry.get_sample_value("file_stat_last_file_size", {"service": "s1", "foo": "bar"}) == 3


def test_failing_service_does_not_stop_others(tmp_path, monkeypatch):
    (tmp_path / "a.gz").write_text("abc")
    app = make_app(tmp_path, f"""
services:
  broken:
    driver: {{name: DriverLocal, config: {{path: "{tmp_path}/*.gz"}}}}
  ok:
    driver: {{name: DriverLocal, config: {{path: "{tmp_path}/*.gz"}}}}
""")

    def boom():
        raise FileNotFoundError("file removed during rotation")

    monkeypatch.setattr(app.exporter_configs["broken"].driver, "get_metrics", boom)
    app.fetch()
    assert app.registry.get_sample_value("file_stat_count", {"service": "ok"}) == 1


def test_undeclared_extra_label_fails_at_startup(tmp_path):
    with pytest.raises(ValueError, match="not declared"):
        make_app(tmp_path, """
services:
  s1:
    driver: {name: DriverLocal, config: {path: "/nope/*"}}
    extra_labels: {foo: bar}
""")


def test_unknown_driver_fails_at_startup(tmp_path):
    with pytest.raises(NotImplementedError, match="NoSuchDriver"):
        make_app(tmp_path, """
services:
  s1:
    driver: {name: NoSuchDriver}
""")
