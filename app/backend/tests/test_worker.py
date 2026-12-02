"""Durable jobs: real V1 validation through the mock provider, bounded retry, lease recovery and fencing."""
from __future__ import annotations

import socket

import pytest
from sqlalchemy import func, select, text

from mailflow_app import jobs
from mailflow_app.ingestion import ingest
from mailflow_app.models import ClassificationRun, Job, Message
from mailflow_app.worker import _store_run, process_one

from .conftest import drain, make_settings


def _message(factory, external_id):
    with factory() as s:
        return s.execute(select(Message).where(Message.external_id == external_id)).scalar_one()


def _job(factory, external_id):
    with factory() as s:
        return s.execute(select(Job).join(Message, Job.message_id == Message.id)
                         .where(Message.external_id == external_id)).scalar_one()


def test_every_fixture_is_classified_through_the_real_v1_contract(seeded):
    with seeded() as s:
        rows = {m.external_id: m for m in s.execute(select(Message)).scalars()}
        runs = s.execute(select(ClassificationRun)).scalars().all()
    assert len(rows) == 18
    assert {k for k, m in rows.items() if m.analysis_status == "ANALYSED"} == set(rows) - {"MF-FICT-0012", "MF-FICT-0013"}
    assert rows["MF-FICT-0012"].analysis_status == "INVALID" and rows["MF-FICT-0012"].eff_priority is None
    assert rows["MF-FICT-0012"].eff_review_required
    assert rows["MF-FICT-0013"].analysis_status == "FAILED" and rows["MF-FICT-0013"].eff_review_required
    assert {k for k, m in rows.items() if m.eff_priority == "P1"} == {"MF-FICT-0002", "MF-FICT-0004", "MF-FICT-0014"}
    assert rows["MF-FICT-0015"].eff_priority == "P2" and rows["MF-FICT-0015"].eff_review_required  # negated evidence
    valid = [r for r in runs if r.status == "VALID"]
    assert all(r.record["record_version"] == "mailflow-v1-record/0.1.0" and r.raw_output for r in valid)
    assert len(runs) == 18  # one run per job: 17 results + 1 recorded failure


def test_bounded_retry_then_success_and_permanent_failure(seeded):
    assert _job(seeded, "MF-FICT-0014").attempts == 2 and _job(seeded, "MF-FICT-0014").status == "SUCCEEDED"
    failed = _job(seeded, "MF-FICT-0013")
    assert (failed.status, failed.attempts, failed.last_error) == ("FAILED", 3, "MOCK_PROVIDER_UNAVAILABLE")


def test_retry_is_delayed_with_backoff(factory, provider, taxonomy, fixtures):
    settings = make_settings(job_backoff_base_seconds=30.0)
    ingest(factory, [f for f in fixtures if f["external_id"] == "MF-FICT-0013"], max_attempts=3)
    assert process_one(factory, provider, taxonomy, settings) == "retry"
    assert process_one(factory, provider, taxonomy, settings) == "idle"  # not due yet
    with factory() as s:
        delay = s.execute(select(Job.run_after - func.now())).scalar_one()
    assert delay.total_seconds() > 20


def test_expired_lease_is_recovered_and_the_old_worker_is_fenced(factory, provider, taxonomy, settings, fixtures):
    ingest(factory, [f for f in fixtures if f["external_id"] == "MF-FICT-0001"], max_attempts=3)
    settings_b = make_settings(worker_id="worker-b")

    class CrashingThenOvertaken:
        name = "mock"

        def classify(self, email, *, attempt):
            # While worker A is "stuck", its lease expires and worker B takes the job over and finishes it.
            with factory() as s, s.begin():
                s.execute(text("UPDATE jobs SET lease_expires_at = now() - interval '1 second'"))
            assert process_one(factory, provider, taxonomy, settings_b) == "succeeded"
            return provider.classify(email, attempt=attempt)

    assert process_one(factory, CrashingThenOvertaken(), taxonomy, settings) == "lost_lease"
    job = _job(factory, "MF-FICT-0001")
    with factory() as s:
        runs = s.execute(select(ClassificationRun).where(ClassificationRun.job_id == job.id)).scalars().all()
    assert job.status == "SUCCEEDED" and job.lease_owner == "worker-b" and job.attempts == 2 and len(runs) == 1


def test_worker_crash_is_recovered_after_lease_expiry(factory, provider, taxonomy, settings, fixtures):
    ingest(factory, [f for f in fixtures if f["external_id"] == "MF-FICT-0005"], max_attempts=3)
    with factory() as s:
        assert jobs.claim(s, owner="crashed-worker", lease_seconds=60) is not None  # then the process dies
    assert process_one(factory, provider, taxonomy, settings) == "idle"  # lease still valid
    with factory() as s, s.begin():
        s.execute(text("UPDATE jobs SET lease_expires_at = now() - interval '1 second'"))
    assert process_one(factory, provider, taxonomy, settings) == "succeeded"
    assert _message(factory, "MF-FICT-0005").analysis_status == "ANALYSED"


def test_repeated_crashes_exhaust_attempts_and_the_message_stays_visible(factory, provider, taxonomy, settings,
                                                                          fixtures):
    ingest(factory, [f for f in fixtures if f["external_id"] == "MF-FICT-0005"], max_attempts=3)
    for _ in range(3):
        with factory() as s:
            assert jobs.claim(s, owner="crashing", lease_seconds=60) is not None
        with factory() as s, s.begin():
            s.execute(text("UPDATE jobs SET lease_expires_at = now() - interval '1 second'"))
    assert process_one(factory, provider, taxonomy, settings) == "failed"
    message = _message(factory, "MF-FICT-0005")
    assert message.analysis_status == "FAILED" and message.eff_review_required
    assert _job(factory, "MF-FICT-0005").last_error == "ATTEMPTS_EXHAUSTED"


def test_result_persistence_is_idempotent_per_job(factory, fixtures, settings):
    ingest(factory, fixtures[:1], max_attempts=3)
    with factory() as s, s.begin():
        job = s.execute(select(Job)).scalar_one()
        message = s.get(Message, job.message_id)
        first = _store_run(s, job, message, status="FAILED", provider="mock", error_code="X")
        second = _store_run(s, job, message, status="FAILED", provider="mock", error_code="Y")
        assert first.id == second.id
        assert s.execute(select(func.count()).select_from(ClassificationRun)).scalar_one() == 1


def test_classification_makes_no_outbound_network_call(factory, provider, taxonomy, settings, fixtures, monkeypatch):
    """PostgreSQL uses libpq (not Python sockets); any Python-level connection attempt fails the test."""
    attempts = []
    real_connect = socket.socket.connect

    def guarded(self, address):
        attempts.append(address)
        raise AssertionError("outbound connection attempted")

    monkeypatch.setattr(socket.socket, "connect", guarded)
    ingest(factory, fixtures, max_attempts=settings.job_max_attempts)
    drain(factory, provider, taxonomy, settings)
    monkeypatch.setattr(socket.socket, "connect", real_connect)
    assert attempts == []


@pytest.mark.parametrize("bad", ["gemini", "vertex", "ollama"])
def test_only_the_mock_provider_can_be_configured(bad):
    from mailflow_app.config import ConfigError, validate_settings
    with pytest.raises(ConfigError):
        validate_settings(make_settings(classifier_provider=bad))
