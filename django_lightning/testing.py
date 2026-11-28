"""Test helpers.

The native engine keeps pooled connections to the database it queried. A test
runner cannot drop a PostgreSQL test database while those are open, so close the
pools before teardown. With pytest-django, add this to your root ``conftest.py``::

    from django_lightning.testing import django_db_setup  # noqa: F401

With Django's test runner, call ``django_lightning.native.close_pools()`` from
``tearDownClass`` (or a custom ``DiscoverRunner.teardown_databases``).

Native queries run on their own connections and only see committed data, so tests
that exercise them need real commits: ``@pytest.mark.django_db(transaction=True)``
or ``TransactionTestCase``.
"""

from __future__ import annotations

import pytest

from django_lightning.native import close_pools


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup):  # noqa: PT004
    """Wrap pytest-django's database setup to close native pools before teardown."""
    yield
    close_pools()
