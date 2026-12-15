import json

import pytest
import xbmc
import xbmcgui

from resources.lib.youtube import innertube, shortsqueue


def vid(n):
    return 'short%06d' % n  # 11 characters, like a video id


class Playlist:
    """Kodi's video playlist: items with paths, and the position playing."""

    def __init__(self, ids, position=0):
        self.items = [xbmcgui.ListItem(path=shortsqueue.play_url(v)) for v in ids]
        self.position = position

    def __getitem__(self, index):
        return self.items[index]

    def size(self):
        return len(self.items)

    def getposition(self):  # noqa: N802 (Kodi API)
        return self.position

    def add(self, url, listitem=None):
        listitem.path = url
        self.items.append(listitem)

    def ids(self):
        return [shortsqueue.video_id(li.path) for li in self.items]


class Api:
    def __init__(self, videos, token='next-token'):
        self.videos = videos
        self.token = token
        self.asked = []

    def shorts_more(self, token):
        self.asked.append(token)
        return [(v, 'https://i.ytimg.com/vi/%s/oar2.jpg' % v) for v in self.videos], self.token


@pytest.fixture(autouse=True)
def no_queue():
    shortsqueue.forget()
    yield
    shortsqueue.forget()


def state():
    raw = xbmcgui.Window(10000).getProperty(shortsqueue.PROPERTY)
    return json.loads(raw) if raw else None


def test_remember_and_forget():
    shortsqueue.remember('tok', vid(9))
    assert state() == {'token': 'tok', 'last': vid(9)}
    shortsqueue.remember(None, vid(9))
    assert state() is None


def test_needs_more_only_near_the_end_of_the_queued_feed():
    ids = [vid(n) for n in range(10)]
    queued = {'token': 't', 'last': vid(9)}
    playing = 'http://127.0.0.1:50152/mpd/%s.mpd'
    assert not shortsqueue.needs_more(queued, ids, 5, playing % vid(5))  # four follow
    assert shortsqueue.needs_more(queued, ids, 6, playing % vid(6))  # three follow
    assert shortsqueue.needs_more(queued, ids, 9, playing % vid(9))
    # Something else plays (a video picked elsewhere), or the playlist ends with another video.
    assert not shortsqueue.needs_more(queued, ids, 9, playing % 'otherxxxxxx')
    assert not shortsqueue.needs_more({'token': 't', 'last': vid(3)}, ids, 9, playing % vid(9))


def test_refill_adds_the_next_batch_without_repeats_and_keeps_going():
    playlist = Playlist([vid(n) for n in range(10)], position=8)
    shortsqueue.remember('tok', vid(9))
    api = Api([vid(9), vid(10), vid(11)], token='tok2')
    shortsqueue.Refill(api=api, playlist=playlist).refill(state(), playlist)
    assert api.asked == ['tok']
    assert playlist.ids() == [vid(n) for n in range(12)]
    assert playlist.items[-1].properties['IsPlayable'] == 'true'
    assert state() == {'token': 'tok2', 'last': vid(11)}


def test_refill_ends_with_the_feed():
    playlist = Playlist([vid(1)])
    shortsqueue.remember('tok', vid(1))
    shortsqueue.Refill(api=Api([vid(2)], token=None), playlist=playlist).refill(state(), playlist)
    assert playlist.ids() == [vid(1), vid(2)]
    assert state() is None


def test_refill_keeps_the_playlist_when_loading_fails():
    class Failing:
        def shorts_more(self, token):
            raise innertube.InnerTubeError('nope')

    playlist = Playlist([vid(1)])
    shortsqueue.remember('tok', vid(1))
    shortsqueue.Refill(api=Failing(), playlist=playlist).refill(state(), playlist)
    assert playlist.ids() == [vid(1)]
    assert state() == {'token': 'tok', 'last': vid(1)}


def test_refill_skips_a_stale_request():
    playlist = Playlist([vid(1)])
    shortsqueue.remember('tok-new', vid(1))
    api = Api([vid(2)])
    shortsqueue.Refill(api=api, playlist=playlist).refill({'token': 'tok-old', 'last': vid(1)}, playlist)
    assert api.asked == []


def test_started_video_of_a_replaced_playlist_drops_the_queue(monkeypatch):
    playlist = Playlist([vid(1), vid(2)], position=1)
    shortsqueue.remember('tok', vid(9))
    monkeypatch.setattr(xbmc.Player, 'PLAYING', 'http://127.0.0.1/mpd/%s.mpd' % vid(2))
    shortsqueue.Refill(api=Api([vid(3)]), playlist=playlist).onAVStarted()
    assert state() is None


def test_shorts_returns_the_feed_and_its_continuation(monkeypatch):
    replies = {
        'reel/reel_item_watch': {'replacementEndpoint': {'reelWatchEndpoint': {'videoId': vid(0)}},
                                 'sequenceContinuation': 'seq1'},
        'reel/reel_watch_sequence': {'entries': [{'command': {'reelWatchEndpoint': {'videoId': v}}}
                                                 for v in (vid(0), vid(1), vid(2))],
                                     'continuation': 'seq2'},
    }
    monkeypatch.setattr(innertube.InnerTube, '_post', lambda self, endpoint, body, client, **kw: replies[endpoint])
    videos, token = innertube.InnerTube().shorts()
    assert [v for v, _ in videos] == [vid(0), vid(1), vid(2)]
    assert token == 'seq2'


def test_shorts_more_ends_without_a_new_continuation(monkeypatch):
    monkeypatch.setattr(innertube.InnerTube, '_post', lambda self, endpoint, body, client, **kw: {
        'entries': [{'command': {'reelWatchEndpoint': {'videoId': vid(5)}}}], 'continuation': 'same'})
    assert innertube.InnerTube().shorts_more('same') == ([(vid(5), 'https://i.ytimg.com/vi/%s/oar2.jpg' % vid(5))],
                                                         None)
