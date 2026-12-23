"""Local pilot account setup, offline backup and guarded erasure. Never sends data."""
from __future__ import annotations
import argparse
import getpass
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from pilot_backup import (
    BackupError,
    create_encrypted_backup,
    restore_backup,
    verify_encrypted_backup,
    validate_database_relative_path,
)

def main():
    # Every command reads or writes private pilot financial material.
    # Restrict newly created data, backups and audit files to the local user.
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--data-dir',
        type=Path,
        default=Path(os.environ.get('ACCOUNTIQ_PILOT_DATA_DIR') or ROOT/'data/pilot'),
    )
    parser.add_argument('--db-path', type=Path, default=None)
    commands = parser.add_subparsers(dest='command', required=True)
    account = commands.add_parser('create-operator')
    account.add_argument('--email', required=True)
    backup = commands.add_parser('backup')
    backup.add_argument('--destination', required=True, type=Path)
    verify = commands.add_parser('verify-backup', help='Verify an encrypted read-back copy without installing a store')
    verify.add_argument('--source', required=True, type=Path)
    verify.add_argument('--scratch-dir', required=True, type=Path, help='Existing operator-only directory on an approved encrypted volume')
    restore = commands.add_parser('restore')
    restore.add_argument('--source', required=True, type=Path)
    restore.add_argument('--confirm-data-dir', required=True, type=Path)
    erase = commands.add_parser('erase-company', help='Preview or erase one company from the private pilot store')
    erase.add_argument('--company-id', required=True, type=int)
    erase.add_argument('--apply', action='store_true', help='Apply the deletion; preview is the default')
    erase.add_argument('--confirm-company-id', type=int)
    erase.add_argument('--expected-user-id', type=int, help=argparse.SUPPRESS)
    erase.add_argument('--require-quiescent', action='store_true', help=argparse.SUPPRESS)
    erase.add_argument('--json', action='store_true', help=argparse.SUPPRESS)
    erase.add_argument('--reason', choices=('client_request', 'retention_expired', 'test_cleanup'))
    erase.add_argument(
        '--delete-unlinked-mappings', action='store_true',
        help='Also remove same-user confirmed mappings with no source document that match this company\'s labels',
    )
    args = parser.parse_args()
    raw_data = args.data_dir.expanduser()
    if raw_data.is_symlink():
        raise SystemExit('Pilot data directory must not be a symlink.')
    data = raw_data.resolve()
    configured_db = args.db_path or Path(
        os.environ.get('ACCOUNTIQ_PILOT_DB_PATH')
        or data/'accountiq.db'
    )
    raw_db_path = configured_db.expanduser()
    if raw_db_path.is_symlink():
        raise SystemExit('Pilot database path must not be a symlink.')
    db_path = raw_db_path.resolve()
    try:
        validate_database_relative_path(db_path.relative_to(data).as_posix())
    except (BackupError, ValueError):
        raise SystemExit('--db-path must be an accountiq.db path inside --data-dir, outside reserved store folders.') from None
    if args.command == 'create-operator':
        email = args.email.strip().lower()
        if '@' not in email: raise SystemExit('Supply the authorised operator email.')
        password = getpass.getpass('New operator password (12+ characters): ')
        if len(password) < 12 or password != getpass.getpass('Repeat password: '):
            raise SystemExit('Passwords must match and contain at least 12 characters.')
        os.environ['ACCOUNTIQ_DB_PATH'] = str(db_path)
        data.mkdir(parents=True, exist_ok=True)
        sys.path.insert(0, str(ROOT/'backend'))
        from db import init_db
        from auth import hash_password
        init_db()
        with closing(sqlite3.connect(db_path)) as db:
            if db.execute('select 1 from users where email=?',(email,)).fetchone():
                raise SystemExit('Account already exists. No role or password was changed.')
            db.execute('insert into users (email,hashed_pw,is_admin) values (?,?,1)',(email,hash_password(password)))
            db.commit()
        print('Operator created in the private pilot database. No email sent.')
    elif args.command == 'backup':
        first = getpass.getpass('New unique backup passphrase (24+ characters): ')
        if len(first) < 24 or first != getpass.getpass('Repeat backup passphrase: '):
            raise SystemExit('Backup passphrases must match and contain at least 24 characters.')
        try:
            count = create_encrypted_backup(args.data_dir, args.destination, first, db_path)
        except (BackupError, OSError) as error:
            raise SystemExit(str(error)) from None
        print(f'Encrypted backup created with hashes for {count} files. Keep its passphrase separately from the backup.')
    elif args.command == 'verify-backup':
        scratch = args.scratch_dir.expanduser().resolve()
        if scratch == data or data in scratch.parents:
            raise SystemExit('Verification scratch must be outside the live pilot data directory.')
        passphrase = getpass.getpass('Backup passphrase: ')
        try:
            result = verify_encrypted_backup(args.source, args.scratch_dir, passphrase)
        except (BackupError, OSError) as error:
            raise SystemExit(str(error)) from None
        print(f"Backup authenticated and verified. {result['file_count']} files checked. No store was installed.")
    elif args.command == 'restore':
        if args.confirm_data_dir.expanduser().resolve() != data:
            raise SystemExit('--confirm-data-dir must exactly match --data-dir after path resolution.')
        if args.source.expanduser().is_symlink():
            raise SystemExit('Backup source must not be a symlink.')
        legacy_plaintext = args.source.expanduser().is_dir()
        passphrase = None if legacy_plaintext else getpass.getpass('Backup passphrase: ')
        if legacy_plaintext:
            print('Legacy plaintext backup detected; verify the source location is controlled and encrypted.')
        try:
            restored_manifest = restore_backup(args.source, args.data_dir, passphrase, db_path)
        except (BackupError, OSError) as error:
            raise SystemExit(str(error)) from None
        if legacy_plaintext:
            print(f'Legacy plaintext backup hash-checked and restored to {data}. Check the store before restarting the app.')
        else:
            print(f'Backup authenticated, verified and restored to {data}. Check the store before restarting the app.')
        if Path(restored_manifest['restore_data_path']).resolve() != data:
            print('Stored source-document paths were rebased for the new data location.')
    else:
        outcome = erase_company(
            data,
            db_path,
            args.company_id,
            apply=args.apply,
            confirmation=args.confirm_company_id,
            reason=args.reason,
            delete_unlinked_mappings=args.delete_unlinked_mappings,
            expected_user_id=args.expected_user_id,
            require_quiescent=args.require_quiescent,
        )
        if args.json:
            print('ACCOUNTIQ_ERASURE_RESULT=' + json.dumps(outcome, sort_keys=True))


def _normalise_source_label(value):
    value = (value or '').lower().strip()
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9\s]', ' ', value)).strip()


def _normalise_confirmed_label(value):
    return re.sub(r'[^a-z0-9]', '', (value or '').lower())


def _table_exists(db, name):
    return db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone() is not None


def _draft_mentions_company(value, company_id, company_name, *, name_is_unique):
    try:
        parsed = json.loads(value or '')
    except (TypeError, ValueError):
        parsed = None

    def visit(item):
        if isinstance(item, dict):
            for key, child in item.items():
                if key.lower() in {'company_id', 'companyid'} and str(child) == str(company_id):
                    return True
                if name_is_unique and key.lower() in {'company_name', 'business_name'}:
                    if str(child).strip().casefold() == company_name.strip().casefold():
                        return True
                if visit(child):
                    return True
        elif isinstance(item, list):
            return any(visit(child) for child in item)
        return False

    if visit(parsed):
        return True
    return bool(
        name_is_unique
        and company_name
        and company_name.casefold() in str(value or '').casefold()
    )


def _check_pilot_paths(data, company_id, documents, report_ids):
    pdf_root = data / 'pdfs'
    export_root = data / 'exports'
    company_dir = pdf_root / str(company_id)
    for root in (pdf_root, export_root):
        if root.is_symlink():
            raise SystemExit(f'Refusing to follow a symlinked pilot directory: {root}')
    if company_dir.is_symlink():
        raise SystemExit(f'Refusing to follow a symlinked company directory: {company_dir}')

    if company_dir.exists():
        resolved_company_dir = company_dir.resolve()
        for path in company_dir.rglob('*'):
            if path.is_symlink():
                raise SystemExit(f'Refusing to erase a company directory containing a symlink: {path}')
        for doc in documents:
            path = Path(doc['filepath']).expanduser()
            if path.is_symlink():
                raise SystemExit(f'Refusing to erase a symlinked source document: {path}')
            resolved_path = path.resolve(strict=False)
            if resolved_path.parent != resolved_company_dir:
                raise SystemExit(
                    f'Refusing to erase a source path outside pdfs/{company_id}: {path}'
                )
    else:
        for doc in documents:
            path = Path(doc['filepath']).expanduser()
            expected = (company_dir / Path(doc['filename']).name).resolve(strict=False)
            if path.resolve(strict=False) != expected:
                raise SystemExit(
                    f'Refusing to erase a source path outside pdfs/{company_id}: {path}'
                )

    export_files = []
    if export_root.exists():
        if not export_root.is_dir():
            raise SystemExit(f'Refusing to erase report exports: {export_root} is not a directory.')
        for report_id in report_ids:
            candidates = [
                export_root / f'report-{report_id}.pdf',
                export_root / f'report-{report_id}-operator-preview.pdf',
                *export_root.glob(f'approved-report-{report_id}-*.pdf'),
            ]
            for path in candidates:
                if not path.exists():
                    continue
                if path.is_symlink() or not path.is_file() or path.resolve().parent != export_root.resolve():
                    raise SystemExit(f'Refusing to erase an unsafe report export path: {path}')
                if path not in export_files:
                    export_files.append(path)
    return company_dir, export_files


def erase_company(
    data, db_path, company_id, *, apply=False, confirmation=None, reason=None,
    delete_unlinked_mappings=False, expected_user_id=None, require_quiescent=False,
):
    if not db_path.is_file():
        raise SystemExit('Pilot database does not exist.')
    if apply and confirmation != company_id:
        raise SystemExit('Apply requires --confirm-company-id to exactly match --company-id.')
    if apply and reason not in {'client_request', 'retention_expired', 'test_cleanup'}:
        raise SystemExit('Apply requires a controlled --reason code.')
    if not apply and (confirmation is not None or reason is not None or delete_unlinked_mappings):
        raise SystemExit('Confirmation, reason and mapping disposition are accepted only with --apply.')

    with closing(sqlite3.connect(db_path, timeout=30)) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        # Lock all database writers before checking the data and moving files.
        # This prevents a concurrent upload/report job from adding new records
        # between the preview and the destructive commit.
        if apply:
            db.execute('PRAGMA secure_delete=ON')
            db.execute('BEGIN IMMEDIATE')
        company = db.execute('SELECT id, name, user_id FROM companies WHERE id=?', (company_id,)).fetchone()
        if company is None:
            raise SystemExit(f'Company {company_id} does not exist in this pilot store.')
        if expected_user_id is not None and company['user_id'] != expected_user_id:
            raise SystemExit('Refusing deletion: this company is not owned by the signed-in account.')
        documents = db.execute(
            'SELECT id, filename, filepath FROM documents WHERE company_id=? ORDER BY id',
            (company_id,),
        ).fetchall()
        document_ids = [row['id'] for row in documents]
        report_ids = [row['id'] for row in db.execute(
            'SELECT id FROM reports WHERE company_id=? ORDER BY id', (company_id,)
        ).fetchall()]
        report_id_set = set(report_ids)

        if apply and require_quiescent:
            active_documents = db.execute(
                """SELECT COUNT(*) FROM documents
                   WHERE company_id=? AND extraction_status IN ('pending', 'processing')""",
                (company_id,),
            ).fetchone()[0]
            if active_documents:
                raise SystemExit('Refusing deletion: wait until all statement files finish processing.')
            active_reports = db.execute(
                """SELECT COUNT(*) FROM reports
                   WHERE company_id=? AND status IN
                     ('queued', 'pending', 'researching', 'generating', 'processing', 'pending_payment')""",
                (company_id,),
            ).fetchone()[0]
            if active_reports:
                raise SystemExit('Refusing deletion: wait until report processing or payment is complete.')
            paid_reports = db.execute(
                """SELECT COUNT(*) FROM purchases p JOIN reports r ON r.id=p.report_id
                   WHERE r.company_id=? AND p.status='paid'""",
                (company_id,),
            ).fetchone()[0]
            released_reports = db.execute(
                """SELECT COUNT(*) FROM pilot_reviews p JOIN reports r ON r.id=p.report_id
                   WHERE r.company_id=? AND (p.state='released' OR p.payment_status IN ('confirmed', 'waived'))""",
                (company_id,),
            ).fetchone()[0]
            if paid_reports or released_reports:
                raise SystemExit(
                    'Refusing deletion: a paid or released report requires the operator to review retention first.'
                )

        if document_ids:
            id_placeholders = ','.join('?' for _ in document_ids)
            target_documents = set(document_ids)
            for intake in db.execute(
                'SELECT report_id, source_document_id, source_document_ids FROM report_intake'
            ).fetchall():
                referenced = set()
                if intake['source_document_id'] is not None:
                    referenced.add(intake['source_document_id'])
                try:
                    referenced.update(int(value) for value in json.loads(intake['source_document_ids'] or '[]'))
                except (TypeError, ValueError):
                    raise SystemExit('Refusing deletion: a report has unreadable source-document links.')
                if referenced & target_documents and intake['report_id'] not in report_id_set:
                    raise SystemExit(
                        f"Refusing deletion: report {intake['report_id']} outside this company references its documents."
                    )
        else:
            id_placeholders = ''

        company_dir, export_files = _check_pilot_paths(data, company_id, documents, report_ids)
        tmp_dir = data / 'pdfs' / '_tmp'
        if tmp_dir.exists() and any(tmp_dir.iterdir()):
            raise SystemExit(
                'Refusing deletion while pdfs/_tmp contains files. Stop the app and resolve that unscoped upload directory first.'
            )

        target_rows = db.execute(
            'SELECT statement, source_text FROM financial_rows WHERE company_id=?', (company_id,)
        ).fetchall()
        target_labels = set()
        target_mapping_keys = set()
        for row in target_rows:
            label = _normalise_source_label(row['source_text'])
            if label:
                target_labels.add(label)
                mapping_label = _normalise_confirmed_label(label)
                if mapping_label:
                    target_mapping_keys.add((row['statement'], mapping_label))
        if document_ids and _table_exists(db, 'label_pattern_sources'):
            source_placeholders = ','.join('?' for _ in document_ids)
            target_patterns = db.execute(
                f'''SELECT DISTINCT p.raw_label, p.statement
                        FROM label_pattern_sources s
                        JOIN label_patterns p ON p.id=s.label_pattern_id
                        WHERE s.source_document_id IN ({source_placeholders})''',
                document_ids,
            ).fetchall()
            for row in target_patterns:
                target_labels.add(row['raw_label'])
                mapping_label = _normalise_confirmed_label(row['raw_label'])
                if mapping_label:
                    target_mapping_keys.add((row['statement'], mapping_label))
        mappings = (
            db.execute(
                f'SELECT COUNT(*) FROM confirmed_label_mappings WHERE source_document_id IN ({id_placeholders})',
                document_ids,
            ).fetchone()[0]
            if document_ids and _table_exists(db, 'confirmed_label_mappings') else 0
        )
        unlinked_mapping_ids = []
        if (
            company['user_id'] is not None
            and target_mapping_keys
            and _table_exists(db, 'confirmed_label_mappings')
        ):
            mapping_conditions = []
            mapping_values = [company['user_id']]
            for statement, mapping_label in sorted(target_mapping_keys):
                mapping_conditions.append('(statement=? AND normalised_label=?)')
                mapping_values.extend((statement, mapping_label))
            if mapping_conditions:
                unlinked_mapping_ids = [row['id'] for row in db.execute(
                    f'''SELECT id FROM confirmed_label_mappings
                        WHERE user_id=? AND source_document_id IS NULL
                          AND ({' OR '.join(mapping_conditions)})''',
                    mapping_values,
                ).fetchall()]
        reports = len(report_ids)
        company_files = sum(1 for path in company_dir.rglob('*') if path.is_file()) if company_dir.exists() else 0
        print(
            f"Company {company_id} ({company['name']}): {len(documents)} source documents, "
            f"{reports} reports, {mappings} source-linked mapping records, "
            f"{company_files + len(export_files)} stored files."
        )
        if unlinked_mapping_ids:
            print(
                f"{len(unlinked_mapping_ids)} same-user confirmed mappings with no source document "
                "match this company's statement and label; apply stops until you explicitly choose their disposition."
            )
        print('The minimal erasure audit log remains; separate backups are not changed.')
        if not apply:
            print('Preview only. Re-run with --apply --confirm-company-id ' + str(company_id) +
                  ' --reason client_request|retention_expired|test_cleanup to apply.')
            return {
                'company_id': company_id,
                'erased': False,
                'source_documents_removed': len(documents),
                'reports_removed': reports,
                'stored_files_removed': company_files + len(export_files),
            }
        if unlinked_mapping_ids and not delete_unlinked_mappings:
            raise SystemExit(
                'Refusing deletion: matching confirmed mappings have no source-document provenance. '
                'Review whether other companies use these reusable mappings; explicitly include '
                '--delete-unlinked-mappings only if removing them is acceptable.'
            )

        audit_path = data / 'erasure-log.jsonl'
        if audit_path.is_symlink():
            raise SystemExit('Refusing to write through a symlinked erasure audit log.')
        if audit_path.exists() and not audit_path.is_file():
            raise SystemExit('Refusing to append to an erasure audit path that is not a regular file.')
        data.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix='.accountiq-erasure-', dir=data))
        moved = []
        committed = False
        source_linked_mappings_removed = 0
        unlinked_mappings_removed = 0
        try:
            # A second ownership check under the same writer lock protects the
            # API caller if account ownership changed after its route lookup.
            if expected_user_id is not None:
                current_owner = db.execute(
                    'SELECT user_id FROM companies WHERE id=?', (company_id,)
                ).fetchone()
                if current_owner is None or current_owner['user_id'] != expected_user_id:
                    raise RuntimeError('Company ownership changed before deletion.')
            staged_company_dir = staging / 'pdfs' / str(company_id)
            if company_dir.exists():
                staged_company_dir.parent.mkdir(parents=True, exist_ok=True)
                os.replace(company_dir, staged_company_dir)
                moved.append((staged_company_dir, company_dir))
            staged_exports = staging / 'exports'
            for path in export_files:
                staged_exports.mkdir(parents=True, exist_ok=True)
                staged = staged_exports / path.name
                os.replace(path, staged)
                moved.append((staged, path))

            if document_ids and _table_exists(db, 'confirmed_label_mappings'):
                source_linked_mappings_removed = db.execute(
                    f'DELETE FROM confirmed_label_mappings WHERE source_document_id IN ({id_placeholders})',
                    document_ids,
                ).rowcount
            if unlinked_mapping_ids and delete_unlinked_mappings:
                unlinked_placeholders = ','.join('?' for _ in unlinked_mapping_ids)
                unlinked_mappings_removed = db.execute(
                    f'''DELETE FROM confirmed_label_mappings
                        WHERE id IN ({unlinked_placeholders}) AND source_document_id IS NULL''',
                    unlinked_mapping_ids,
                ).rowcount
            for table, field in (('wizard_drafts', 'content'), ('wizard_draft_items', 'content')):
                if not _table_exists(db, table):
                    continue
                columns = {row['name'] for row in db.execute(f'PRAGMA table_info({table})')}
                select_columns = ['rowid', field]
                if 'user_id' in columns:
                    select_columns.append('user_id')
                if 'draft_key' in columns:
                    select_columns.append('draft_key')
                rows = db.execute(f'SELECT {", ".join(select_columns)} FROM {table}').fetchall()
                same_name_count = db.execute(
                    'SELECT COUNT(*) FROM companies WHERE user_id IS ? AND name=?',
                    (company['user_id'], company['name']),
                ).fetchone()[0]
                for draft in rows:
                    if table == 'wizard_draft_items' and company['user_id'] is not None and draft['user_id'] != company['user_id']:
                        continue
                    candidate = draft[field]
                    key = draft['draft_key'] if 'draft_key' in columns else ''
                    matches = _draft_mentions_company(
                        candidate, company_id, company['name'], name_is_unique=same_name_count == 1
                    ) or (f'company:{company_id}' in str(key).casefold())
                    if matches:
                        db.execute(f'DELETE FROM {table} WHERE rowid=?', (draft['rowid'],))

            if report_ids:
                placeholders = ','.join('?' for _ in report_ids)
                db.execute(f'DELETE FROM reports WHERE id IN ({placeholders})', report_ids)
            if document_ids:
                db.execute(f'DELETE FROM financial_rows WHERE document_id IN ({id_placeholders})', document_ids)
            db.execute('DELETE FROM financial_rows WHERE company_id=?', (company_id,))
            db.execute('DELETE FROM documents WHERE company_id=?', (company_id,))

            for label in target_labels:
                patterns = db.execute(
                    'SELECT id FROM label_patterns WHERE raw_label=?', (label,)
                ).fetchall()
                for pattern in patterns:
                    pattern_id = pattern['id']
                    remaining_sources = set()
                    if _table_exists(db, 'label_pattern_sources'):
                        remaining_sources.update(row['source_document_id'] for row in db.execute(
                            'SELECT source_document_id FROM label_pattern_sources WHERE label_pattern_id=?',
                            (pattern_id,),
                        ).fetchall())
                    remaining = db.execute(
                        'SELECT document_id, source_text FROM financial_rows'
                    ).fetchall()
                    remaining_sources.update(
                        row['document_id'] for row in remaining
                        if row['document_id'] is not None
                        and _normalise_source_label(row['source_text']) == label
                    )
                    if not remaining_sources:
                        db.execute('DELETE FROM label_patterns WHERE id=?', (pattern_id,))
                    else:
                        db.execute(
                            'UPDATE label_patterns SET match_count=? WHERE id=?',
                            (len(remaining_sources), pattern_id),
                        )

            db.execute('DELETE FROM companies WHERE id=?', (company_id,))
            violations = db.execute('PRAGMA foreign_key_check').fetchall()
            if violations:
                raise RuntimeError(f'Foreign-key check failed ({len(violations)} violations); deletion rolled back.')
            db.commit()
            committed = True
        except Exception:
            if not committed:
                db.rollback()
                for staged, original in reversed(moved):
                    if staged.exists():
                        original.parent.mkdir(parents=True, exist_ok=True)
                        os.replace(staged, original)
            raise

        cleanup_ok = True
        try:
            shutil.rmtree(staging)
        except OSError:
            cleanup_ok = False
        database_compaction_ok = True
        try:
            if db.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()[0] != 0:
                raise sqlite3.OperationalError('WAL checkpoint is busy.')
            db.execute('VACUUM')
            if db.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()[0] != 0:
                raise sqlite3.OperationalError('Final WAL checkpoint is busy.')
        except sqlite3.Error:
            database_compaction_ok = False
        record = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'company_id': company_id,
            'reason': reason,
            'source_documents_removed': len(documents),
            'reports_removed': reports,
            'source_linked_mappings_removed': source_linked_mappings_removed,
            'unlinked_mappings_removed': unlinked_mappings_removed,
            'stored_files_removed': company_files + len(export_files),
            'staged_file_cleanup_complete': cleanup_ok,
            'database_compaction_complete': database_compaction_ok,
        }
        with audit_path.open('a', encoding='utf-8') as audit:
            audit.write(json.dumps(record, sort_keys=True) + '\n')
            audit.flush()
            os.fsync(audit.fileno())
        if cleanup_ok and database_compaction_ok:
            print(f'Company {company_id} erased from the active pilot store; audit record appended.')
        elif not cleanup_ok:
            print(f'Company {company_id} database records were erased, but staged files remain at {staging}.')
        else:
            print(f'Company {company_id} records were removed and logged, but database compaction needs operator review.')
        return {
            'company_id': company_id,
            'erased': True,
            'source_documents_removed': len(documents),
            'reports_removed': reports,
            'stored_files_removed': company_files + len(export_files),
            'staged_file_cleanup_complete': cleanup_ok,
            'database_compaction_complete': database_compaction_ok,
        }

if __name__ == '__main__': main()
