from backend.services.clip_selector import ClipCandidate, select_clips
from backend.services.story_structure import StoryClip, sequence_story


def test_selector_avoids_adjacent_duplicates():
    candidates = [
        ClipCandidate(id='1', start=0, end=2, score=0.9, speaker='s1', shot_scale='medium', setting='room', motion_type='pan', visual_embedding=[1, 0], transcript='a'),
        ClipCandidate(id='2', start=2, end=4, score=0.8, speaker='s1', shot_scale='medium', setting='room', motion_type='pan', visual_embedding=[1, 0], transcript='b'),
        ClipCandidate(id='3', start=4, end=6, score=0.7, speaker='s2', shot_scale='wide', setting='street', motion_type='tracking', visual_embedding=[0, 1], transcript='c'),
    ]
    selected = select_clips(candidates, target_seconds=8, pacing='medium', include_keywords=[], exclude_keywords=[])
    assert all(c.id != '2' for c in selected)


def test_story_structure_contains_hook_and_payoff():
    clips = [
        StoryClip(id='a', score=0.8, text='intro', visual_motion=0.4, source_start=1),
        StoryClip(id='b', score=0.9, text='key moment', visual_motion=0.7, source_start=10),
        StoryClip(id='c', score=0.85, text='so the answer is done', visual_motion=0.5, source_start=20),
    ]
    sequence, valid = sequence_story(clips, source_duration=30)
    assert sequence[0]['phase'] == 'hook'
    assert sequence[-1]['phase'] == 'payoff'
    assert valid is True
