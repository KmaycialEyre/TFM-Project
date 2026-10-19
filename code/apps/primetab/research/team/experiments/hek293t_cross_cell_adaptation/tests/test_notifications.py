from __future__ import annotations

from pipeline.notifications import notify


class Response:
    status_code = 200

    def raise_for_status(self):
        return None


def test_notification_records_success(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("BARK_URL", "https://example.invalid/key")
    monkeypatch.setattr("pipeline.notifications.requests.get", lambda *args, **kwargs: Response())
    assert notify(tmp_path, "test", "title", "body") is True
    assert (tmp_path / "notifications" / "events.jsonl").is_file()
