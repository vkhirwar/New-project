from backend.services.refinement import apply_refinement


def _state():
    return {
        'clips': [
            {'id': 'a', 'sourceStart': 0.0, 'sourceEnd': 2.0, 'editStart': 0.0, 'editEnd': 2.0, 'highlightScore': 0.6, 'phase': 'hook'},
            {'id': 'b', 'sourceStart': 2.0, 'sourceEnd': 4.0, 'editStart': 2.0, 'editEnd': 4.0, 'highlightScore': 0.7, 'phase': 'build'},
            {'id': 'c', 'sourceStart': 4.0, 'sourceEnd': 6.0, 'editStart': 4.0, 'editEnd': 6.0, 'highlightScore': 0.9, 'phase': 'payoff'},
        ],
        'totalDuration': 6.0,
    }


def _candidates():
    return [
        {'id': 'x1', 'sourceStart': 10.0, 'sourceEnd': 12.0, 'highlightScore': 0.95},
        {'id': 'x2', 'sourceStart': 12.0, 'sourceEnd': 14.0, 'highlightScore': 0.85},
    ]


def test_refinement_merge_not_replace():
    state, added, removed, modified = apply_refinement(_state(), 'different_opening', None, None, _candidates())
    assert len(state['clips']) == 3
    assert 'a' in removed
    assert added
    assert 'b' not in removed
    assert 'c' not in removed
    assert modified == []


def test_remove_clip_keeps_minimum_two():
    state, added, removed, _ = apply_refinement(_state(), 'remove_clip', 'b', None, _candidates())
    assert 'b' in removed
    assert len(state['clips']) >= 2
    assert state['totalDuration'] > 0
    assert isinstance(added, list)
