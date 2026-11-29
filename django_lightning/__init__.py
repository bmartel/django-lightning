"""django-lightning: a Rust-native fast path and production toolkit for Django.

Add ``"django_lightning"`` to ``INSTALLED_APPS`` of any Django project that runs
on django-bolt. Importing this package does not import Django settings; the
submodules do that lazily, so it is safe to import from a settings module.
"""

__version__ = "1.6.1"
