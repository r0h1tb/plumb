"""Single source of truth for the version.

Deliberately import-free: ``pyproject.toml`` reads ``__version__`` from here
statically via ``[tool.setuptools.dynamic]``, which only works if the module can
be parsed without executing the package. Keep it that way — an import here means
the build has to import all of Plumb just to learn its version number.
"""

__version__ = "0.1.0"
