#!/usr/bin/env python3
"""update_dblp_database.py [--db DB] [--limit N]

Download the newest monthly DBLP dump, also when a dump exists, and replace
the local database that verify_references.py reads with a database built from
it. The download, the checks of the dump, the location of the database, and
the build are those of build_dblp_database.py. The database is replaced only
when the new build is complete, so a failed download or build leaves the old
database in place.

Options:
  --db DB     the database to replace (default: $AI_SLOP_DBLP, else ~/dblp/dblp.db)
  --limit N   stop after N publications (a quick test build)

Exit codes: 0 when the new database is in place, 1 when the download or the
build failed, 2 on invalid arguments.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_dblp_database import DEFAULT_DB, ENV_VAR, build_database, db_path, download_dump  # noqa: E402


def main(argv):
    p = argparse.ArgumentParser(description='Download the newest DBLP dump and replace the local database.')
    p.add_argument('--db', default=None, help=f'database to replace (default: ${ENV_VAR}, else {DEFAULT_DB})')
    p.add_argument('--limit', type=int, default=None, help='stop after N publications')
    args = p.parse_args(argv[1:])
    out = db_path(args.db)
    if not download_dump(out.parent / 'dblp.xml.gz'):
        return 1
    return build_database(out.parent / 'dblp.xml.gz', out, args.limit)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
