.. _administration_scripts:

Administration Scripts
======================

Most administration features are available to administrators through the user interface. Some features which are rarely used or which would be useful for scripting purposes are available as scripts, so that they can be run using the SampleDB command line interface.

If you are running SampleDB using Docker, you can execute these scripts using ``docker exec -it <container_name> sampledb``, e.g. if you named the container ``sampledb-server``, you could get the list of actions like this:

.. code-block:: bash

   docker exec -it sampledb-server sampledb list_actions

To make it easier, you can set an alias like so:

.. code-block:: bash

   alias sampledb="docker exec -it <container_name> sampledb"

Add this in your .bashrc or .zshrc depending if you use respectively bash or zsh as shell.

To get a list of all available scripts, you can run:

.. code-block:: bash

    sampledb help

To then get a list of all actions, for example, you can run:

.. code-block:: bash

    sampledb list_actions

To get information on how to run one of these scripts, you can run pass the `help` parameter to it:

.. code-block:: bash

    sampledb list_actions help

Optional Text Search Index
--------------------------

The simple object text search can use an optional PostgreSQL trigram index on
the text representation of the current objects' JSONB data. To create it, run:

.. code-block:: bash

    sampledb setup_text_search_index

This installs the ``pg_trgm`` extension if necessary, creates
``objects_current_data_trgm_idx`` concurrently and updates table statistics.
The database account needs permission to install the extension (or a database
administrator must install it first) and must be allowed to create the index.
Index creation permits normal reads and writes, but can take time, wait for
existing transactions, and increase database load and disk usage.

The index is optional and is not created by application startup or migrations.
Once created, PostgreSQL maintains it as objects change and it is used for
the simple text search.
Short or common search terms may benefit less. The index includes JSON keys
and metadata as well as text values; it does not generally accelerate advanced
searches on individual fields. Writes incur additional index maintenance.

To inspect its definition, validity and disk usage, run:

.. code-block:: bash

    sampledb setup_text_search_index --status

To remove the index without removing object data or the extension, run:

.. code-block:: bash

    sampledb setup_text_search_index --drop
