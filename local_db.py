"""Private PostgreSQL cluster for this macOS account. No TCP listener."""
import os
import pwd
import subprocess
import sys
from pathlib import Path

from sqlalchemy import URL, create_engine

ROOT = Path.home() / 'Library/Application Support/JDA_Telegram_Bot'
DATA = ROOT / 'pg17'
BIN = Path('/Library/PostgreSQL/17/bin')
PORT = 55432


def url():
    host = Path(os.getenv('DB_PATH') or ROOT).expanduser()
    if not host.is_absolute() or ',' in str(host):
        raise ValueError('DB_PATH must point to a local PostgreSQL socket directory')
    # Set only in the native server unit. Docker and macOS retain 55432.
    port = int(os.environ.get('JDA_PG_PORT', PORT))
    if not 1 <= port <= 65535:
        raise ValueError('Invalid PostgreSQL port')
    return URL.create('postgresql+psycopg2', username='jda_app', database='jda_bot',
                      query={'host':str(host), 'port':str(port)})


def managed():
    target = url()
    return target.query['host'] == str(ROOT) and target.query['port'] == str(PORT)


def owner_url(user, database):
    return URL.create('postgresql+psycopg2', username=user, database=database,
                      query={'host':str(ROOT), 'port':str(PORT)})


def run(program, *args, check=True):
    return subprocess.run([BIN/program, '-D', DATA, *args], check=check).returncode


def start():
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    if ROOT.is_symlink() or ROOT.stat().st_uid != os.getuid() or ROOT.stat().st_mode & 0o077:
        raise RuntimeError('Private PostgreSQL directory required')
    owner = pwd.getpwuid(os.getuid()).pw_name
    if not (DATA/'PG_VERSION').exists():
        run('initdb', '--locale=C', '--encoding=UTF8', '--auth-local=peer', '--auth-host=reject')
        with (DATA/'postgresql.conf').open('a') as conf:
            conf.write(f"\nlisten_addresses = ''\nport = {PORT}\nunix_socket_directories = '{str(ROOT).replace(chr(39), chr(39)*2)}'\nunix_socket_permissions = 0700\nlog_statement = 'none'\nlog_min_error_statement = panic\n")
        (DATA/'pg_ident.conf').write_text(f'botmap "{owner}" jda_app\n')
        (DATA/'pg_hba.conf').write_text('local jda_bot jda_app peer map=botmap\nlocal all all peer\n')
    if run('pg_ctl','status',check=False):
        run('pg_ctl','-l',ROOT/'server.log','-w','start')
    engine = create_engine(owner_url(owner,'postgres'), isolation_level='AUTOCOMMIT')
    with engine.connect() as conn:
        if not conn.exec_driver_sql("SELECT 1 FROM pg_roles WHERE rolname='jda_app'").scalar():
            conn.exec_driver_sql('CREATE ROLE jda_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE')
        if not conn.exec_driver_sql("SELECT 1 FROM pg_database WHERE datname='jda_bot'").scalar():
            conn.exec_driver_sql('CREATE DATABASE jda_bot OWNER jda_app')
    engine.dispose()


if __name__ == '__main__':
    if sys.argv[1:] == ['stop']:
        run('pg_ctl','-w','stop')
    else:
        start()
