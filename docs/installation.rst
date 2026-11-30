Installation
============

Compatibility
-------------

* Python: 3.9, 3.10, 3.11, 3.12, 3.13, 3.14
* Django: 3.2, 4.0, 4.1, 4.2, 5.0, 5.1, 5.2, 6.0, 6.1


Installation
------------

Recommended way to install is via pip:

.. code-block:: bash

    $ pip install django-db-mailer

    # do not forget collect your project static on production servers
    $ python manage.py collectstatic


.. _basic:

Settings configuration
----------------------

Add ``dbmail`` and ``django.contrib.sites`` to ``INSTALLED_APPS`` in the settings.py:

.. code-block:: python

    INSTALLED_APPS = (
        ...
        'django.contrib.sites',
        'dbmail',
        ...
    )
    SITE_ID = 1


DB initialization
-----------------

Create application tables on database:


.. code-block:: bash

    $ python manage.py migrate
