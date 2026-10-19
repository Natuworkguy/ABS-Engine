# Copyright (C) Natuworkguy
# See the LICENSE file for GPLv3

"""
Object Script Entities (OSE) module for the engine.
"""

from . import Entity
from .types import EntityScriptType

from typing import Any, Optional, Callable


def _script_defines(scriptobj: EntityScriptType, name: str) -> bool:
    """
    Check whether scriptobj itself defines ``name``, rather than inheriting
    it from :class:`engine.core.__init__.Entity`. Since script classes are commonly
    subclasses of :class:`engine.core.__init__.Entity` (for typing convenience), a
    plain hasattr() check would also match its own init/update/event,
    causing infinite recursion when they are dispatched.


    Args:
        scriptobj (EntityScriptType): The script object to check.
        name (str): The name of the method to check for.

    Returns:
        bool: True if scriptobj defines ``name``, False otherwise.
    """

    func: Optional[Callable] = getattr(scriptobj, name, None)
    return func is not None and func is not getattr(Entity, name, None)


class ObjectScriptEntity(Entity):
    """
    Factory-like entity wrapper that attaches a Python object script.
    """

    def __new__(
        cls,
        *args: Any,
        scriptobj: EntityScriptType,
        entitytype: type[Entity] = Entity,
        **kwargs: Any
    ) -> Any:
        """
        Create an :class:`engine.core.__init__.Entity` (or ``entitytype``) configured
        to dispatch lifecycle calls to ``scriptobj``.

        Args:
            *args (Any): Positional arguments forwarded to
                ``entitytype``.
            scriptobj (EntityScriptType): Object script providing optional
                init, update, and event methods.
            entitytype (type[Entity]): Entity class to create, such as
                :class:`engine.core.entity3d.Entity3D` or
                :class:`engine.core.text.Text`. Defaults to
                :class:`engine.core.__init__.Entity`.
            **kwargs (Any): Keyword arguments forwarded to
                ``entitytype``.

        Returns:
            Any: ``entitytype`` instance with object-script dispatch metadata
                attached.
        """

        if "scriptfile" in kwargs:
            del kwargs["scriptfile"]
        entity = entitytype(*args, **kwargs)

        entity.scriptfile_funcs = {
            "init": _script_defines(scriptobj, "init"),
            "update": _script_defines(scriptobj, "update"),
            "event": _script_defines(scriptobj, "event"),
        }

        setattr(entity, "scriptfile_module", scriptobj)  # noqa: B010

        return entity

    def __init__(self, *args: Any, scriptobj: EntityScriptType, **kwargs: Any) -> None: ...  # noqa: E704
