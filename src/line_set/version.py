"""Version markers for the Line Set package and its declaration.

``__version__`` is declared at the package root and re-exported here.
``SET_VERSION`` marks the reviewed revision of the set declaration in
:mod:`line_set.registry`, so a digest can be discussed against a named
revision rather than against a floating tuple.

Neither marker says anything about the sibling line packages. Their versions
are read at runtime and reported per line; they are never mirrored here.
"""

from __future__ import annotations

from . import __version__ as __version__

SET_VERSION = "2026.11.08"
