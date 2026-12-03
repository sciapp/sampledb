# coding: utf-8
"""
Manage the optional trigram index for simple object text searches.

Usage: sampledb setup_text_search_index [--status|--drop]

Without options, install pg_trgm if needed and create the index concurrently.
--status reports the index definition, validity and disk usage.
--drop removes the index concurrently, keeping pg_trgm installed.
"""

import sys
import typing

import sqlalchemy

from .. import config


INDEX_NAME = 'objects_current_data_trgm_idx'


def _get_index(connection: sqlalchemy.engine.Connection, schema: str) -> typing.Optional[sqlalchemy.engine.RowMapping]:
    return connection.execute(sqlalchemy.text("""
        SELECT i.indisvalid, i.indisready,
               pg_get_indexdef(i.indexrelid) AS definition,
               pg_size_pretty(pg_relation_size(c.oid)) AS size,
               (i.indrelid = to_regclass('objects_current')
                AND am.amname = 'gin' AND i.indnatts = 1
                AND opc.opcname = 'gin_trgm_ops'
                AND opc.opcnamespace = e.extnamespace
                AND pg_get_expr(i.indexprs, i.indrelid) = '(data)::character varying'
                AND i.indcollation[0] = 'pg_catalog."default"'::regcollation
                AND i.indpred IS NULL) AS expected_definition
        FROM pg_class AS c
        JOIN pg_namespace AS n ON n.oid = c.relnamespace
        LEFT JOIN pg_index AS i ON i.indexrelid = c.oid
        LEFT JOIN pg_am AS am ON am.oid = c.relam
        LEFT JOIN pg_opclass AS opc ON opc.oid = i.indclass[0]
        LEFT JOIN pg_extension AS e ON e.extname = 'pg_trgm'
        WHERE n.nspname = :schema AND c.relname = :name
    """), {'schema': schema, 'name': INDEX_NAME}).mappings().first()


def _manage_index(connection: sqlalchemy.engine.Connection, mode: str) -> None:
    schema = connection.execute(sqlalchemy.text("""
        SELECT n.nspname FROM pg_class AS c
        JOIN pg_namespace AS n ON n.oid = c.relnamespace
        WHERE c.oid = to_regclass('objects_current')
    """)).scalar_one_or_none()
    if schema is None:
        raise ValueError('objects_current is missing; initialize the database with SampleDB first.')
    quote = connection.dialect.identifier_preparer.quote
    index_name = f'{quote(schema)}.{quote(INDEX_NAME)}'
    table_name = f'{quote(schema)}.objects_current'
    index = _get_index(connection, schema)

    if mode == '--status':
        extension_installed = connection.execute(sqlalchemy.text("""
            SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'pg_trgm')
        """)).scalar_one()
        print(f'pg_trgm installed: {extension_installed}')
        if index is None:
            print(f'Index {index_name}: not installed')
        else:
            print(f'Index: {index_name}')
            print(f'Valid: {index["indisvalid"]}; ready: {index["indisready"]}')
            print(f'Expected definition: {bool(index["expected_definition"])}')
            print(f'Size: {index["size"]}')
            print(f'Definition: {index["definition"]}')
        return

    if index is not None:
        if not index['expected_definition']:
            raise ValueError(f'{index_name} exists with a different definition; inspect it using --status.')
        if mode == '--drop':
            connection.execute(sqlalchemy.text(f'DROP INDEX CONCURRENTLY {index_name}'))
            print(f'Removed index {index_name}. pg_trgm remains installed.')
            return
        if not index['indisvalid'] or not index['indisready']:
            raise ValueError(f'{index_name} is not valid or ready. Run --drop, then retry setup.')
        print(f'Index {index_name} is already installed and valid.')
        return

    if mode == '--drop':
        print(f'Index {index_name}: not installed')
        return

    connection.execute(sqlalchemy.text('CREATE EXTENSION IF NOT EXISTS pg_trgm'))
    extension_schema = connection.execute(sqlalchemy.text("""
        SELECT n.nspname FROM pg_extension AS e
        JOIN pg_namespace AS n ON n.oid = e.extnamespace
        WHERE e.extname = 'pg_trgm'
    """)).scalar_one()
    print(f'Creating index {index_name}. This may take a while.', flush=True)
    # PostgreSQL creates an index in its table's schema; its name must be unqualified here.
    connection.execute(sqlalchemy.text(
        f'CREATE INDEX CONCURRENTLY {quote(INDEX_NAME)} ON {table_name} '
        f'USING gin ((CAST(data AS VARCHAR)) {quote(extension_schema)}.gin_trgm_ops)'
    ))
    connection.execute(sqlalchemy.text(f'ANALYZE {table_name}'))
    print(f'Created index {index_name}.')


def main(arguments: typing.List[str]) -> None:
    if arguments not in ([], ['--status'], ['--drop']):
        print(__doc__)
        sys.exit(1)
    database_uri = getattr(config, 'SQLALCHEMY_DATABASE_URI', None)
    if not database_uri:
        print('Error: SAMPLEDB_SQLALCHEMY_DATABASE_URI is required.', file=sys.stderr)
        sys.exit(1)
    try:
        engine = sqlalchemy.create_engine(database_uri, **config.SQLALCHEMY_ENGINE_OPTIONS)
        try:
            # Concurrent index operations must run outside a transaction.
            with engine.connect().execution_options(isolation_level='AUTOCOMMIT') as connection:
                _manage_index(connection, arguments[0] if arguments else '')
        finally:
            engine.dispose()
    except (sqlalchemy.exc.SQLAlchemyError, ValueError) as exc:
        error = exc.orig if isinstance(exc, sqlalchemy.exc.DBAPIError) else exc
        print(f'Error managing text search index: {error}', file=sys.stderr)
        sys.exit(1)
