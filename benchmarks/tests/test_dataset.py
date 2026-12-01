from mailflow_benchmark.catalog import Catalog
from mailflow_benchmark.config import Settings
from mailflow_benchmark.dataset import load_dataset
from mailflow_benchmark.prompt import build_prompt, preflight_prompt


def test_fixture_and_context_budget():
    settings = Settings()
    catalog = Catalog()
    cases, digest = load_dataset(settings.dataset, catalog)
    assert len(cases) == 71
    assert len([x for x in cases if x.split == "test"]) == 31
    assert len(digest) == 64
    assert all(preflight_prompt(build_prompt(catalog, c.email), 4096, 512)[0] for c in cases)
    assert all("expected" not in build_prompt(catalog, c.email) for c in cases)


def test_distinct_scenarios_and_synthetic_addresses():
    cases, _ = load_dataset(Settings().dataset, Catalog())
    assert len({c.scenario_id for c in cases}) == len(cases)
    assert all(c.email["sender"].endswith("@exemple.invalid") for c in cases)
