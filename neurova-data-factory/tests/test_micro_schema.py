from neurova_factory.schemas.micro_v1 import MicroSample

def test_micro_schema_valid():
    sample = {
        "sample_id":"MICRO_TEST_1",
        "vertical":"b2c",
        "persona_mode":"Companion",
        "safety_level":"low",
        "intent":"validate",
        "tone":"warm",
        "user_input":"test",
        "assistant_output":"test",
        "ui_actions":["ASK_ONE_GENTLE_Q"],
        "notes":""
    }
    MicroSample(**sample)
