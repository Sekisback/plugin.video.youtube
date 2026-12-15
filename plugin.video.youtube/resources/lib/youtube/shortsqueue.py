# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 plugin.video.youtube
"""The Shorts feed as an endless playlist, as in the TV app: the main menu's Shorts plays a first batch, and once
only a few of them are left the service adds the next batch the feed's continuation brings.

The plugin keeps the continuation in a window property with the last video it queued. When Kodi's video playlist
no longer ends with that video, something else replaced it, and the property is dropped."""
import json
import re
import threading
import urllib.parse

import xbmc
import xbmcgui

from . import http, innertube, kodi, relay

PROPERTY = 'youtube.shorts_queue'
AHEAD = 3  # add the next batch when this many videos or fewer are left after the one starting
PLAY_ID = re.compile(r'[?&]v=([A-Za-z0-9_-]{11})')


def remember(token, last_id):
    """From the plugin, after queueing a batch: the feed continues with `token` after `last_id`."""
    window = xbmcgui.Window(10000)
    if token and last_id:
        window.setProperty(PROPERTY, json.dumps({'token': token, 'last': last_id}))
    else:
        window.clearProperty(PROPERTY)


def forget():
    xbmcgui.Window(10000).clearProperty(PROPERTY)


def video_id(url):
    match = PLAY_ID.search(url or '')
    return match.group(1) if match else None


def play_url(video):
    """The plugin's play URL (router.url_for('play', v=...); the service doesn't load the router)."""
    return 'plugin://%s/play/?%s' % (kodi.ADDON_ID, urllib.parse.urlencode({'v': video}))


def queued_ids(playlist):
    return [video_id(playlist[index].getPath()) for index in range(playlist.size())]


def needs_more(state, ids, position, playing_file):
    """Whether to add the next batch: the playlist is still the queued feed (it ends with the last video queued),
    the video starting is its one at `position`, and AHEAD or fewer follow it."""
    if not ids or ids[-1] != state.get('last') or not 0 <= position < len(ids):
        return False
    if not ids[position] or ids[position] not in (playing_file or ''):
        return False
    return len(ids) - 1 - position <= AHEAD


class Refill(xbmc.Player):
    """Lives in the service; adds the feed's next batch to the playlist when it nears its end."""

    def __init__(self, api=None, playlist=None):
        super().__init__()
        self.api = api
        self.playlist = playlist
        self.lock = threading.Lock()

    def _playlist(self):
        return self.playlist or xbmc.PlayList(xbmc.PLAYLIST_VIDEO)

    def onAVStarted(self):  # noqa: N802 (Kodi API)
        raw = xbmcgui.Window(10000).getProperty(PROPERTY)
        if not raw:
            return
        state = json.loads(raw)
        playlist = self._playlist()
        ids = queued_ids(playlist)
        if ids and ids[-1] != state.get('last'):
            forget()  # the playlist was replaced
            return
        try:
            playing = self.getPlayingFile()
        except RuntimeError:  # playback already ended
            return
        if needs_more(state, ids, playlist.getposition(), playing):
            threading.Thread(target=self.refill, args=(state, playlist), name='youtube-shorts', daemon=True).start()

    def refill(self, state, playlist):
        if not self.lock.acquire(blocking=False):
            return  # a batch is on its way
        try:
            self._add_batch(state, playlist)
        finally:
            self.lock.release()

    def _add_batch(self, state, playlist):
        raw = xbmcgui.Window(10000).getProperty(PROPERTY)
        if not raw or json.loads(raw) != state:
            return  # added already, or the playlist was replaced meanwhile
        api = self.api or innertube.InnerTube()
        try:
            videos, token = api.shorts_more(state['token'])
        except (innertube.InnerTubeError, http.HTTPError) as exc:
            kodi.log('could not load more Shorts: %s' % exc)
            return
        seen = set(queued_ids(playlist))
        added = []
        for video, thumb in videos:
            if video in seen:
                continue
            seen.add(video)
            li = xbmcgui.ListItem(video, offscreen=True)
            relay.set_art(li, {'thumb': thumb, 'icon': thumb})
            li.getVideoInfoTag().setTitle(video)
            li.setProperty('IsPlayable', 'true')
            playlist.add(play_url(video), li)
            added.append(video)
        kodi.log('added %d Shorts to the playlist' % len(added))
        # A batch of only repeats keeps the feed going from the same place.
        remember(token, added[-1] if added else state['last'])
