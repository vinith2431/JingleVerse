from copy import deepcopy
import json

import pytest

from domain.catalog import (
    catalog_summary_for_planner,
    load_catalog,
    resolve_ornament_prompt,
    resolve_pack,
    resolve_spin_prompt,
    resolve_warmup,
    validate_catalog,
)
from domain_port import DomainError


def test_default_catalog_loads_and_validates():
    catalog = load_catalog()
    assert set(catalog["tones"]) == {"cozy", "playful", "competitive"}
    assert len(catalog["warmups"]) >= 3
    assert len(catalog["quizPacks"]) >= 4
    assert len(catalog["ornamentPrompts"]) >= 3
    assert len(catalog["spinPrompts"]) >= 6


def test_every_pack_resolves_short_and_standard_counts():
    catalog = load_catalog()
    for pack in catalog["quizPacks"]:
        short_pack = resolve_pack(catalog, pack["id"], 1)
        standard_pack = resolve_pack(catalog, pack["id"], 2)
        assert len(short_pack["questions"]) == 1
        assert len(standard_pack["questions"]) == 2
        assert short_pack["questions"][0]["id"] == pack["questions"][0]["id"]


def test_resolve_warmup_ornament_and_spin():
    catalog = load_catalog()
    assert resolve_warmup(catalog, "festive_traditions_poll")["tone"] == "cozy"
    assert resolve_ornament_prompt(catalog, "wish_for_friends")["tone"] == "cozy"
    assert resolve_spin_prompt(catalog, "spin_truth_memory")["category"] == "truth"


def test_planner_summary_contains_no_answer_keys():
    catalog = load_catalog()
    summary_text = json.dumps(catalog_summary_for_planner(catalog))
    assert "correctIndex" not in summary_text
    assert "explanation" not in summary_text


def test_unknown_pack_or_insufficient_questions_fails():
    catalog = load_catalog()
    with pytest.raises(DomainError) as exc_info:
        resolve_pack(catalog, "does_not_exist", 1)
    assert exc_info.value.code == "INVALID_INPUT"

    with pytest.raises(DomainError):
        resolve_pack(catalog, "winter_easy", 99)

    with pytest.raises(DomainError):
        resolve_pack(catalog, "winter_easy", True)  # type: ignore[arg-type]


def test_duplicate_ids_and_options_fail_validation():
    base = load_catalog()

    dup_warmup = deepcopy(base)
    dup_warmup["warmups"].append(deepcopy(dup_warmup["warmups"][0]))
    with pytest.raises(DomainError):
        validate_catalog(dup_warmup)

    dup_question = deepcopy(base)
    dup_question["quizPacks"][1]["questions"][0]["id"] = dup_question["quizPacks"][0]["questions"][0]["id"]
    with pytest.raises(DomainError):
        validate_catalog(dup_question)

    dup_options = deepcopy(base)
    dup_options["quizPacks"][0]["questions"][0]["options"][1] = dup_options["quizPacks"][0]["questions"][0]["options"][0]
    with pytest.raises(DomainError):
        validate_catalog(dup_options)


def test_invalid_correct_index_and_missing_file_fail(tmp_path):
    base = load_catalog()

    bool_idx = deepcopy(base)
    bool_idx["quizPacks"][0]["questions"][0]["correctIndex"] = True
    with pytest.raises(DomainError):
        validate_catalog(bool_idx)

    oob_idx = deepcopy(base)
    oob_idx["quizPacks"][0]["questions"][0]["correctIndex"] = 4
    with pytest.raises(DomainError):
        validate_catalog(oob_idx)

    with pytest.raises(DomainError):
        load_catalog(tmp_path / "missing.json")
