import pytest
import xbmcaddon
import xbmcplugin
from test_router import run, video

from resources.lib.youtube import http, icons, kodi, pages, parser, relatedmix, router
from resources.lib.youtube.innertube import InnerTubeError


def vid(name):
    return name.ljust(11, 'x')


def page(items, token=None):
    return {'header': None, 'tabs': [], 'continuation': token, 'shelves': [
        {'title': '', 'items': items, 'continuation': None, 'shorts': False, 'endpoint': None}]}


class FakePages:
    """What relatedmix reads of pages.Pages: pages by their desc, an exception raised instead of returned."""

    def __init__(self, history, related=None):
        self.history = history  # the history's pages in order, the next one's token is its number
        self.related = related or {}
        self.fetched = []

    @staticmethod
    def _account_key():
        return 'guest'

    def fetch(self, desc):
        self.fetched.append(desc)
        if desc['ep'] == 'browse':
            return self.history[int(desc.get('ctoken') or 0)]
        found = self.related.get(desc['v'], page([]))
        if isinstance(found, Exception):
            raise found
        return found


@pytest.fixture(autouse=True)
def parsed(monkeypatch):
    monkeypatch.setattr(parser, 'parse_page', lambda resp: resp)


def ids(items):
    return [item['id'] for item in items]


def test_the_list_takes_turns_among_the_last_watched_videos_each_video_once():
    source = FakePages([page([video(vid('w1')), video(vid('w2'))])], {
        vid('w1'): page([video(vid('a')), video(vid('b')), video(vid('c'))]),
        vid('w2'): page([video(vid('b')), video(vid('d'))])})
    assert ids(relatedmix.videos(source)) == [vid('a'), vid('b'), vid('d'), vid('c')]


def test_watched_videos_and_what_is_no_video_are_left_out():
    playlist = dict(video(vid('p')), kind='playlist')
    source = FakePages([page([video(vid('w1')), video(vid('s1'), short=True)])], {
        vid('w1'): page([playlist, video(vid('s1')), video(vid('w1')), video(vid('a'))])})
    assert ids(relatedmix.videos(source)) == [vid('a')]


def test_shorts_are_no_starting_point_and_the_history_is_read_on_past_them():
    source = FakePages([page([video(vid('s%d' % n), short=True) for n in range(30)], token='1'),
                        page([video(vid('w1'))])], {vid('w1'): page([video(vid('a'))])})
    assert ids(relatedmix.videos(source)) == [vid('a')]
    assert [d['v'] for d in source.fetched if d['ep'] == 'next'] == [vid('w1')]


def test_only_the_last_ten_watched_videos_count_and_no_more_history_than_needed_is_read():
    source = FakePages([page([video(vid('w%d' % n)) for n in range(15)], token='1')])
    assert relatedmix.videos(source) == []
    assert sorted(d['v'] for d in source.fetched if d['ep'] == 'next') == [vid('w%d' % n) for n in range(10)]
    assert sum(d['ep'] == 'browse' for d in source.fetched) == 1


def test_a_history_of_shorts_only_is_not_read_forever():
    source = FakePages([page([video(vid('s'), short=True)], token='0')])
    assert relatedmix.videos(source) == []
    assert len(source.fetched) == relatedmix.HISTORY_PAGES


def test_a_video_whose_related_videos_fail_costs_only_its_own():
    source = FakePages([page([video(vid('w1')), video(vid('w2')), video(vid('w3'))])], {
        vid('w1'): InnerTubeError('x'), vid('w2'): http.HTTPError(500, '', ''), vid('w3'): page([video(vid('a'))])})
    assert ids(relatedmix.videos(source)) == [vid('a')]


def test_after_another_video_only_its_related_videos_are_asked_for():
    """The add-on drops the cached pages after every video, and asks YouTube one thing a second."""
    related = {vid('w1'): page([video(vid('a'))]), vid('w2'): page([video(vid('b'))])}
    relatedmix.videos(FakePages([page([video(vid('w1'))])], related))
    kodi.Cache.prune(0)
    source = FakePages([page([video(vid('w2')), video(vid('w1'))])], related)
    assert ids(relatedmix.videos(source)) == [vid('b'), vid('a')]
    assert [d['v'] for d in source.fetched if d['ep'] == 'next'] == [vid('w2')]


def test_the_list_ends_at_its_limit(monkeypatch):
    monkeypatch.setattr(relatedmix, 'VIDEOS', 2)
    source = FakePages([page([video(vid('w1'))])], {vid('w1'): page([video(vid(n)) for n in 'abc'])})
    assert ids(relatedmix.videos(source)) == [vid('a'), vid('b')]


def test_the_main_menu_has_related_videos_only_while_the_setting_is_on():
    assert icons.RELATED_MIX not in [e['id'] for e in pages.add_on_entries()]
    xbmcaddon.SETTINGS[relatedmix.SETTING] = True
    assert [e['id'] for e in pages.add_on_entries()] == [icons.RELATED_MIX, icons.LOCAL_SUBSCRIPTIONS,
                                                         icons.FAVOURITES]


def test_the_menu_entry_opens_the_listing():
    run('')._add_menu_entry(pages.related_mix_entry())
    url, _, folder = xbmcplugin.ITEMS[-1]
    assert url == router.url_for('related/watched') and folder


def test_the_listing_shows_the_videos(monkeypatch):
    monkeypatch.setattr(relatedmix, 'videos', lambda source: [video(vid('a')), video(vid('b'))])
    run('related/watched').dispatch()
    assert [u.split('v=')[1] for u, _, _ in xbmcplugin.ITEMS] == [vid('a'), vid('b')]


def test_an_empty_listing_says_why(monkeypatch, english):
    english(30915)
    said = []
    monkeypatch.setattr(relatedmix, 'videos', lambda source: [])
    monkeypatch.setattr(router.Plugin, '_notify', staticmethod(lambda message, error=False: said.append(message)))
    run('related/watched').dispatch()
    assert len(said) == 1 and 'history' in said[0]


def test_the_tv_interface_lists_them_in_rows(monkeypatch):
    from resources.lib.youtube.tv import window
    monkeypatch.setattr(relatedmix, 'videos', lambda source: [video(vid('a')), video(vid('b'))])
    tv = window.TVWindow()
    assert [i['id'] for row in tv._related_mix_rows() for i in row.items] == [vid('a'), vid('b')]
    monkeypatch.setattr(relatedmix, 'videos', lambda source: [])
    assert [i['kind'] for row in tv._related_mix_rows() for i in row.items] == ['action']


def test_the_tv_interface_opens_the_entry(monkeypatch):
    from resources.lib.youtube.tv import window
    pushed = []
    tv = window.TVWindow()
    monkeypatch.setattr(tv, '_push', lambda screen, **kwargs: pushed.append(kwargs))
    tv._open_entry(pages.related_mix_entry())
    assert pushed == [{'replace': True, 'entry': icons.RELATED_MIX}]
