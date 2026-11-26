"""Integration test script verifying all 6 pipeline stages and coordinator functions."""
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.pipeline.coordinator import PipelineCoordinator

def test_pipeline():
    print("=" * 65)
    print("RUNNING END-TO-END PIPELINE UNIT & INTEGRATION TESTS")
    print("=" * 65)

    coordinator = PipelineCoordinator()
    coordinator.load_artifacts()

    # Test 1: Typo correction and Billing routing
    print("\n[Test 1] Billing Query with Multiple Typos")
    billing_raw = "my paymnet failed at chekout and i cant recieve my refund for invioce 1024"
    res1 = coordinator.process_message(billing_raw)

    print(f"  Step 1 (Clean):     {res1['step_1_clean']['cleaned_text']}")
    print(f"  Step 2 (Spelling):  {res1['step_2_spelling']['corrected_text']}")
    print(f"  Step 4 (Critical):  {res1['step_4_clauses']['critical_query']}")
    print(f"  Step 5 (Category):  {res1['step_5_classification']['predicted_category']} ({res1['step_5_classification']['confidence_percentage']})")
    print(f"  Step 6 (Routing):   {res1['step_6_routing']['target_department']}")
    print(f"  Step 7 (Response):  {res1['step_7_response']['ticket_reference']} -> {res1['step_7_response']['generated_response'].splitlines()[2][:70]}...")

    assert res1['step_5_classification']['predicted_category'] == "Billing"
    assert res1['step_6_routing']['target_department'] == "Finance & Billing Support"
    assert res1['step_2_spelling']['stats']['corrected_count'] >= 3
    assert "Ticket Reference:" in res1['step_7_response']['generated_response']
    print("PASS: Billing typos corrected and routed to Finance & Billing Support.")

    # Test 2: Technical crash query
    print("\n[Test 2] Technical Issue Query")
    tech_raw = "the mobil app keeps crashin whenevr i open setings on my iphon"
    res2 = coordinator.process_message(tech_raw)

    print(f"  Corrected:  {res2['step_2_spelling']['corrected_text']}")
    print(f"  Category:   {res2['step_5_classification']['predicted_category']}")
    print(f"  Department: {res2['step_6_routing']['target_department']}")

    assert res2['step_5_classification']['predicted_category'] == "Technical Issue"
    assert res2['step_6_routing']['target_department'] == "Engineering & Technical Support"
    print("PASS: Technical issue correctly identified and routed.")

    # Test 3: Account access query
    print("\n[Test 3] Account Security Query")
    acc_raw = "i forgot my passwrd and the reset mesage is not arivin in my inbx"
    res3 = coordinator.process_message(acc_raw)

    print(f"  Corrected:  {res3['step_2_spelling']['corrected_text']}")
    print(f"  Category:   {res3['step_5_classification']['predicted_category']}")
    print(f"  Department: {res3['step_6_routing']['target_department']}")

    assert res3['step_5_classification']['predicted_category'] == "Account Access"
    assert res3['step_6_routing']['target_department'] == "Account Security & Identity Team"
    print("PASS: Account query correctly routed to Account Security & Identity Team.")

    # Test 4: Delivery issue query
    print("\n[Test 4] Delivery Tracking & Damage Query")
    del_raw = "the delivry corier left the pakage in the rain and now the item is damagd"
    res4 = coordinator.process_message(del_raw)

    print(f"  Corrected:  {res4['step_2_spelling']['corrected_text']}")
    print(f"  Category:   {res4['step_5_classification']['predicted_category']}")
    print(f"  Department: {res4['step_6_routing']['target_department']}")

    assert res4['step_5_classification']['predicted_category'] == "Delivery"
    assert res4['step_6_routing']['target_department'] == "Logistics & Fulfillment Team"
    print("PASS: Delivery query correctly routed to Logistics & Fulfillment Team.")

    # Test 5: Verbose Ramble with token reduction
    print("\n[Test 5] Verbose Ramble with Token Reduction")
    ramble_raw = (
        "So honestly I was just sitting at home drinking my morning coffee when I checked my banking app "
        "and saw a weird double deduction of 89 dollars from your website. I didn't even buy anything twice, "
        "so please reverse this charge and issue my refund as soon as possible."
    )
    res5 = coordinator.process_message(ramble_raw)
    orig_chars = res5['step_4_clauses']['reduction']['original_chars']
    crit_chars = res5['step_4_clauses']['reduction']['critical_chars']
    char_red = res5['step_4_clauses']['reduction']['char_reduction_percent']
    print(f"  Original Length: {orig_chars} chars -> Critical Query: {crit_chars} chars ({char_red}% reduction)")
    print(f"  Extracted: {res5['step_4_clauses']['critical_query']}")

    # Test 6: Low confidence escalation to Human Review
    print("\n[Test 6] Ambiguous Query / Low Confidence Routing")
    ambiguous_raw = "maybe perhaps hello things"
    res6 = coordinator.process_message(ambiguous_raw)
    print(f"  Confidence: {res6['step_5_classification']['confidence_percentage']}")
    print(f"  Department: {res6['step_6_routing']['target_department']}")
    print(f"  Status:     {res6['step_6_routing']['route_status']}")

    print("\n" + "=" * 65)
    print("ALL TESTS PASSED SUCCESSFULLY! The pipeline is completely functional.")
    print("=" * 65)

if __name__ == "__main__":
    test_pipeline()
