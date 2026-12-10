import pytest

from scripts.migrate_claims_chat_gpt_split import (
    CHAT_INSURANCE_COUNT,
    EXPECTED_CLAIM_COUNT,
    build_claim_assignments,
)


def _claims(count=EXPECTED_CLAIM_COUNT):
    return [
        {
            "_id": f"mongo-{index:03d}",
            "claim_id": f"CLM-2026-{index:06d}",
            "tenant_id": None,
        }
        for index in range(1, count + 1)
    ]


def test_185_claims_are_split_93_to_chat_and_92_to_gpt_in_claim_id_order():
    claims = list(reversed(_claims()))

    assignments = build_claim_assignments(
        claims, "ten_chat", "ten_gpt", EXPECTED_CLAIM_COUNT
    )

    chat = [claim["claim_id"] for claim, tenant_id in assignments if tenant_id == "ten_chat"]
    gpt = [claim["claim_id"] for claim, tenant_id in assignments if tenant_id == "ten_gpt"]

    assert len(chat) == 93
    assert len(gpt) == 92
    assert chat == [f"CLM-2026-{index:06d}" for index in range(1, 94)]
    assert gpt == [f"CLM-2026-{index:06d}" for index in range(94, 186)]


def test_claim_allocation_rejects_inventory_count_mismatch():
    with pytest.raises(ValueError, match="Expected exactly 185 claims"):
        build_claim_assignments(_claims(184), "ten_chat", "ten_gpt")


def test_claim_allocation_rejects_duplicate_claim_ids():
    claims = _claims()
    claims[-1]["claim_id"] = claims[0]["claim_id"]

    with pytest.raises(ValueError, match="Duplicate Claim IDs"):
        build_claim_assignments(claims, "ten_chat", "ten_gpt")


def test_claim_allocation_rejects_missing_claim_id():
    claims = _claims()
    claims[0]["claim_id"] = ""

    with pytest.raises(ValueError, match="missing/invalid Claim ID"):
        build_claim_assignments(claims, "ten_chat", "ten_gpt")


def test_claim_allocation_rejects_existing_conflicting_tenant_assignment():
    claims = _claims()
    claims[0]["tenant_id"] = "ten_gpt"

    with pytest.raises(ValueError, match="different tenant assignment"):
        build_claim_assignments(claims, "ten_chat", "ten_gpt")


def test_claim_allocation_rejects_same_tenant_for_both_insurers():
    with pytest.raises(ValueError, match="different non-empty tenant IDs"):
        build_claim_assignments(_claims(), "ten_chat", "ten_chat")


def test_claim_allocation_preserves_correct_existing_assignments():
    claims = _claims()
    claims[0]["tenant_id"] = "ten_chat"
    claims[-1]["tenant_id"] = "ten_gpt"

    assignments = build_claim_assignments(claims, "ten_chat", "ten_gpt")

    assert assignments[0][1] == "ten_chat"
    assert assignments[-1][1] == "ten_gpt"
    assert len(assignments[:CHAT_INSURANCE_COUNT]) == 93
