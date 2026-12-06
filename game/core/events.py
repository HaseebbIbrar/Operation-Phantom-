"""Minimal publish/subscribe event bus.

Gameplay systems *emit* events (``clue_collected``, ``objective_completed``...)
and UI/save systems *subscribe* to them.  This keeps modules decoupled: the
inventory does not need to know that a HUD toast exists.
"""
from collections import defaultdict


class EventBus:
    def __init__(self):
        self._subscribers = defaultdict(list)

    def subscribe(self, event_name, callback):
        if callback not in self._subscribers[event_name]:
            self._subscribers[event_name].append(callback)

    def unsubscribe(self, event_name, callback):
        if callback in self._subscribers[event_name]:
            self._subscribers[event_name].remove(callback)

    def emit(self, event_name, **data):
        # copy so callbacks may (un)subscribe while being notified
        for callback in list(self._subscribers[event_name]):
            callback(**data)

    def clear(self):
        self._subscribers.clear()


bus = EventBus()
