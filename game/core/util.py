"""Small engine helpers."""
from ursina import Entity, destroy as _ursina_destroy


def destroy_tree(entity, *args, **kwargs):
    """Destroy an entity *and all of its descendant entities*.

    Ursina's ``destroy`` only removes the entity itself: child entities stay in
    ``scene.entities`` (their recursive destruction is commented out in
    Ursina 8.3), so they keep being updated every frame, and buttons of a
    closed menu could still react.  Always use this for hierarchies.
    """
    if entity is None:
        return
    stack, order = [entity], []
    while stack:
        e = stack.pop()
        order.append(e)
        try:
            stack.extend(c for c in e.children if isinstance(c, Entity))
        except Exception:
            pass
    for e in reversed(order):          # children first
        try:
            _ursina_destroy(e, *args, **kwargs)
        except Exception:
            pass
