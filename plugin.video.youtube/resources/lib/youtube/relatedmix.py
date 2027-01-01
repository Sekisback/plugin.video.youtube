# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 plugin.video.youtube
"""Related videos in the main menu: what YouTube relates to the videos the account watched last, as one list, as
version 7's Related videos listed them. Shorts are no starting point: an evening of them would be all it lists.
An entry of the main menu while the related_mix setting is on."""
import os

from . import kodi, parser, tasks

SETTING = 'related_mix'
SEEDS = 10  # the videos watched last whose related videos are listed
HISTORY_PAGES = 5  # pages of the history read at most to find them, past the Shorts among them
VIDEOS = 100  # videos listed at most
WORKERS = 5
RELATED_TTL = 6 * 3600  # how long a watched video's related videos are kept


class RelatedCache(kodi.Cache):
    """Each watched video's related videos, in a folder of their own, which Cache.prune(0) after every video leaves:
    YouTube is asked one thing a second, so reading them all again would take a dozen seconds every time."""
    folder = os.path.join(kodi.CACHE_DIR, 'related')


def enabled():
    return kodi.setting_bool(SETTING)


def _items(page):
    return [item for shelf in page['shelves'] for item in shelf['items'] if item['kind'] == 'video' and item.get('id')]


def _next_token(page):
    return page['continuation'] or next((s['continuation'] for s in page['shelves'] if s['continuation']), None)


def last_watched(pages):
    """(the ids of the last SEEDS videos watched, newest first and without Shorts, every id read on the way)."""
    seeds, watched = [], set()
    desc = {'ep': 'browse', 'id': 'FEhistory'}
    for _ in range(HISTORY_PAGES):
        page = parser.parse_page(pages.fetch(desc))
        for item in _items(page):
            if item['id'] not in watched and not item['short']:
                seeds.append(item['id'])
            watched.add(item['id'])
        token = _next_token(page)
        if len(seeds) >= SEEDS or not token:
            break
        desc = {'ep': 'browse', 'ctoken': token}
    return seeds[:SEEDS], watched


def _related(pages, seed):
    """The videos YouTube relates to this one, for the account signed in."""
    key = '%s:%s' % (pages._account_key(), seed)
    items = RelatedCache.get(key, RELATED_TTL)
    if items is None:
        items = _items(parser.parse_page(pages.fetch({'ep': 'next', 'v': seed})))
        RelatedCache.set(key, items)
    return items


def videos(pages):
    """The videos related to the last ones watched, taking turns among those (the first of each, the second of
    each, ...), each once and without the watched ones. `pages` is a pages.Pages."""
    seeds, seen = last_watched(pages)
    kodi.prune_dir(RelatedCache.folder, RELATED_TTL)
    found = tasks.run_parallel(seeds, lambda seed: _related(pages, seed), WORKERS, 'youtube-related', 'related videos')
    rows = [found[seed] for seed in seeds if seed in found]
    mixed = []
    for turn in range(max(map(len, rows), default=0)):
        for row in rows:
            if turn < len(row) and row[turn]['id'] not in seen:
                seen.add(row[turn]['id'])
                mixed.append(row[turn])
    return mixed[:VIDEOS]
