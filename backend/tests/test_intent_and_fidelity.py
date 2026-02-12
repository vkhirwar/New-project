from backend.services.intent_parser import parse_intent
from backend.services.fidelity_validator import validate_fidelity


def test_intent_parser_duration_and_pacing_mapping():
    intent = parse_intent('Make a fast 30 seconds hype cut with music')
    assert intent['targetDuration']['min'] == 27
    assert intent['targetDuration']['max'] == 33
    assert intent['style']['pacing'] == 'fast'
    assert intent['style']['energy'] > 0.7
    assert intent['music']['requested'] is True


def test_fidelity_validator_strict_duration_fail():
    edit_state = {
        'totalDuration': 10,
        'editIntent': {
            'targetDuration': {'min': 27, 'max': 33, 'priority': 'strict'},
            'contentFocus': {'includeKeywords': [], 'excludeKeywords': []},
        },
        'clips': [],
    }
    valid, errors = validate_fidelity(edit_state)
    assert valid is False
    assert 'STRICT_DURATION_MISMATCH' in errors
