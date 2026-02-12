from backend.services.edit_state_validator import validate_edit_state_payload


def test_validator_catches_corruption_patterns():
    state = {
        'id': 'x',
        'clips': [
            {'id': 'a', 'sourceStart': 2, 'sourceEnd': 1, 'editStart': 0, 'editEnd': 1, 'phase': 'build'},
            {'id': 'b', 'sourceStart': 1, 'sourceEnd': 4, 'editStart': 0.5, 'editEnd': 2, 'phase': 'payoff'},
        ],
        'source': {'duration': 3},
        'totalDuration': 9,
    }
    valid, errors = validate_edit_state_payload(state)
    assert valid is False
    assert any(e.startswith('INVALID_CLIP_RANGE') for e in errors)
    assert any(e.startswith('TIMELINE_OVERLAP') for e in errors)
    assert 'MISSING_HOOK' in errors
