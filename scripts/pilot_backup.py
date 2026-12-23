"""Encrypted, authenticated backups for the private AccountIQ pilot store."""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import stat
import tarfile
import tempfile
from contextlib import closing
from datetime import datetime, timezone

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt


_MAGIC = b"AIQBK"
_VERSION = b"\x01"
_SALT_BYTES = 16
_NONCE_BYTES = 12
_TAG_BYTES = 16
_HEADER_BYTES = len(_MAGIC) + len(_VERSION) + _SALT_BYTES + _NONCE_BYTES
_CHUNK_BYTES = 1024 * 1024
_MIN_PASSPHRASE_LENGTH = 24


class BackupError(ValueError):
    """A backup could not be created, verified, or safely restored."""


class _EncryptingWriter:
    def __init__(self, output, encryptor):
        self._output = output
        self._encryptor = encryptor
        self._position = 0

    def write(self, data):
        encrypted = self._encryptor.update(data)
        if encrypted:
            self._output.write(encrypted)
        self._position += len(data)
        return len(data)

    def flush(self):
        self._output.flush()

    def tell(self):
        return self._position

    def close(self):
        # The caller owns the output stream and must append the GCM tag.
        self.flush()


class _HashingReader:
    def __init__(self, source):
        self._source = source
        self.digest = hashlib.sha256()

    def read(self, size=-1):
        data = self._source.read(size)
        self.digest.update(data)
        return data


def _derive_key(passphrase: str, salt: bytes) -> bytes:
    if not isinstance(passphrase, str) or not passphrase or len(passphrase) > 4096:
        raise BackupError("The backup passphrase is invalid or too long.")
    try:
        material = passphrase.encode("utf-8")
    except UnicodeEncodeError:
        raise BackupError("The backup passphrase cannot be encoded as UTF-8.") from None
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(material)


def _sqlite_document_filepaths(db: sqlite3.Connection) -> list[str]:
    if db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='documents'"
    ).fetchone() is None:
        return []
    columns = {row[1] for row in db.execute("PRAGMA table_info(documents)")}
    if "filepath" not in columns:
        raise BackupError("Pilot documents table has no filepath column.")
    return [row[0] for row in db.execute("SELECT filepath FROM documents")]


def _sqlite_document_hashes(db: sqlite3.Connection) -> list[tuple[str, str]]:
    """Read upload digests when present; older stores may lack this column."""
    columns = {row[1] for row in db.execute("PRAGMA table_info(documents)")}
    if "content_sha256" not in columns:
        return []
    return [(path, digest) for path, digest in db.execute(
        "SELECT filepath, content_sha256 FROM documents WHERE content_sha256 IS NOT NULL AND content_sha256 != ''"
    )]


def _validate_document_hashes(records: list[tuple[str, str]], original_dir: Path, hashes: dict[str, str]) -> None:
    for stored_path, digest in records:
        try:
            relative = Path(stored_path).relative_to(original_dir).as_posix()
        except (TypeError, ValueError):
            raise BackupError("A recorded upload hash has an invalid document path.") from None
        if not isinstance(digest, str) or len(digest) != 64 or any(
            character not in "0123456789abcdef" for character in digest
        ) or hashes.get(relative) != digest:
            raise BackupError("An archived document does not match its recorded upload SHA-256.")


def _sqlite_snapshot(db_path: Path) -> tuple[bytes, list[str], list[tuple[str, str]]]:
    if db_path.is_symlink() or not db_path.is_file():
        raise BackupError("Pilot database must be a regular file, not a symlink.")
    try:
        with closing(sqlite3.connect(db_path)) as source, closing(sqlite3.connect(":memory:")) as target:
            source.backup(target)
            if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise BackupError("The SQLite online backup failed its integrity check.")
            document_filepaths = _sqlite_document_filepaths(target)
            return target.serialize(), document_filepaths, _sqlite_document_hashes(target)
    except sqlite3.Error as error:
        raise BackupError(f"The SQLite online backup failed: {error}") from None


def _validate_snapshot_document_paths(
    document_filepaths: list[str],
    data_dir: Path,
    archived_files: set[str],
) -> None:
    for stored_path in document_filepaths:
        if not isinstance(stored_path, str) or not stored_path:
            raise BackupError("A pilot document has an empty or invalid stored path.")
        path = Path(stored_path).expanduser()
        if not path.is_absolute() or path.is_symlink():
            raise BackupError("A pilot document path must be an absolute regular file path.")
        try:
            resolved = path.resolve(strict=True)
            relative = resolved.relative_to(data_dir)
        except (OSError, RuntimeError, ValueError):
            raise BackupError("A pilot document path is missing or outside the data directory.") from None
        if resolved != path or len(relative.parts) < 2 or relative.parts[0].casefold() != "pdfs":
            raise BackupError("A pilot document path is not a canonical path under the pdfs directory.")
        if not stat.S_ISREG(resolved.stat().st_mode):
            raise BackupError("A pilot document path is not a regular file.")
        if relative.as_posix() not in archived_files:
            raise BackupError("A referenced pilot document is missing from the backup file set.")


def _rebase_document_filepaths(
    database_path: Path,
    payload: Path,
    source_data_dir: Path,
    target_data_dir: Path,
) -> None:
    try:
        with closing(sqlite3.connect(database_path)) as db:
            db.execute("PRAGMA journal_mode=DELETE")
            if db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='documents'"
            ).fetchone() is None:
                return
            columns = {row[1] for row in db.execute("PRAGMA table_info(documents)")}
            if "filepath" not in columns:
                raise BackupError("Pilot documents table has no filepath column.")
            rows = db.execute("SELECT rowid, filepath FROM documents").fetchall()
            for row_id, stored_path in rows:
                if not isinstance(stored_path, str) or not Path(stored_path).is_absolute():
                    raise BackupError("Cannot relocate a relative or invalid stored document path.")
                try:
                    relative = Path(stored_path).relative_to(source_data_dir)
                except ValueError:
                    raise BackupError("Cannot relocate a document path outside the original data directory.") from None
                if (
                    len(relative.parts) < 2
                    or relative.parts[0].casefold() != "pdfs"
                    or any(part in {"", ".", ".."} for part in relative.parts)
                ):
                    raise BackupError("Cannot relocate a document path outside the archived pdfs directory.")
                archived_file = payload.joinpath(*relative.parts)
                if archived_file.is_symlink() or not archived_file.is_file():
                    raise BackupError("A referenced source document is missing from the verified backup.")
                relocated_path = target_data_dir.joinpath(*relative.parts)
                if str(relocated_path) != stored_path:
                    db.execute(
                        "UPDATE documents SET filepath=? WHERE rowid=?",
                        (str(relocated_path), row_id),
                    )
            db.commit()
    except sqlite3.Error as error:
        raise BackupError(f"Could not update document paths for the restore location: {error}") from None
    _check_sqlite(database_path)


def _relative_member(name: str) -> PurePosixPath:
    if not isinstance(name, str) or not name or "\\" in name or name.startswith("/"):
        raise BackupError("The backup contains an unsafe file path.")
    parts = name.rstrip("/").split("/")
    if not parts or any(part in {"", ".", ".."} for part in parts):
        raise BackupError("The backup contains an unsafe file path.")
    path = PurePosixPath(*parts)
    if not (
        path.as_posix() in {"accountiq.db", "erasure-log.jsonl", "manifest.json", "pdfs", "exports"}
        or path.as_posix().startswith("pdfs/")
        or path.as_posix().startswith("exports/")
    ):
        raise BackupError("The backup contains a file outside its allowed store paths.")
    return path


def validate_database_relative_path(name: str) -> PurePosixPath:
    if not isinstance(name, str) or not name or "\\" in name or name.startswith("/"):
        raise BackupError("Database path in backup manifest is invalid.")
    parts = name.split("/")
    if any(part in {"", ".", ".."} for part in parts) or parts[-1] != "accountiq.db":
        raise BackupError("Database path in backup manifest is invalid.")
    reserved_roots = {"accountiq.db", "erasure-log.jsonl", "exports", "manifest.json", "pdfs"}
    if len(parts) > 1 and parts[0].casefold() in reserved_roots:
        raise BackupError("Database path cannot overlap a reserved pilot store path.")
    return PurePosixPath(*parts)


def _source_tree(data_dir: Path):
    for folder_name in ("pdfs", "exports"):
        root = data_dir / folder_name
        if root.is_symlink():
            raise BackupError(f"Refusing to back up an unsafe {folder_name} path.")
        if not root.exists():
            continue
        if not root.is_dir():
            raise BackupError(f"Refusing to back up an unsafe {folder_name} path.")
        yield root
        for path in sorted(root.rglob("*")):
            if path.is_symlink():
                raise BackupError(f"Refusing to back up a symlink: {path}")
            if not path.is_dir() and not path.is_file():
                raise BackupError(f"Refusing to back up a non-regular file: {path}")
            yield path


def _add_directory(archive: tarfile.TarFile, data_dir: Path, path: Path) -> None:
    name = path.relative_to(data_dir).as_posix()
    info = tarfile.TarInfo(name)
    info.type = tarfile.DIRTYPE
    info.mode = 0o700
    info.mtime = 0
    archive.addfile(info)


def _add_file(
    archive: tarfile.TarFile,
    data_dir: Path,
    path: Path,
    hashes: dict[str, str],
) -> None:
    name = path.relative_to(data_dir).as_posix()
    safe_name = _relative_member(name).as_posix()
    before = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode):
        raise BackupError(f"Refusing to back up a non-regular file: {path}")
    info = tarfile.TarInfo(safe_name)
    info.size = before.st_size
    info.mode = 0o600
    info.mtime = 0
    reader = _HashingReader(path.open("rb"))
    try:
        archive.addfile(info, reader)
    finally:
        reader._source.close()
    after = path.stat(follow_symlinks=False)
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
        after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns
    ):
        raise BackupError(f"A source file changed during backup: {path}")
    hashes[safe_name] = reader.digest.hexdigest()


def create_encrypted_backup(
    data_dir: Path,
    destination: Path,
    passphrase: str,
    database_path: Path | None = None,
) -> int:
    """Create a single-file encrypted backup without writing plaintext staging files."""
    raw_data_dir = data_dir.expanduser()
    if raw_data_dir.is_symlink():
        raise BackupError("Pilot data directory must not be a symlink.")
    data_dir = raw_data_dir.resolve()
    raw_database_path = (database_path or data_dir / "accountiq.db").expanduser()
    if raw_database_path.is_symlink():
        raise BackupError("Pilot database path must not be a symlink.")
    database_path = raw_database_path.resolve()
    try:
        database_relative_path = validate_database_relative_path(
            database_path.relative_to(data_dir).as_posix()
        )
    except ValueError:
        raise BackupError("Pilot database must remain inside the private data directory.") from None
    raw_destination = destination.expanduser()
    if raw_destination.is_symlink():
        raise BackupError("Backup destination must not be a symlink.")
    destination = raw_destination.resolve()
    if not database_path.is_file():
        raise BackupError("Pilot database does not exist.")
    if destination.exists():
        raise BackupError("Choose a new backup file; existing destinations are never overwritten.")
    if not destination.parent.is_dir():
        raise BackupError("Backup destination parent must already exist.")
    if destination == data_dir or data_dir in destination.parents:
        raise BackupError("Store the encrypted backup outside the live pilot data directory.")
    if not isinstance(passphrase, str) or len(passphrase) < _MIN_PASSPHRASE_LENGTH:
        raise BackupError(
            f"Use a unique backup passphrase of at least {_MIN_PASSPHRASE_LENGTH} characters."
        )

    database, document_filepaths, document_hashes = _sqlite_snapshot(database_path)
    source_paths = list(_source_tree(data_dir))
    archived_files = {
        path.relative_to(data_dir).as_posix()
        for path in source_paths
        if path.is_file()
    }
    erasure_log = data_dir / "erasure-log.jsonl"
    if erasure_log.is_symlink():
        raise BackupError("Refusing to back up a symlinked erasure log.")
    if erasure_log.exists():
        if not erasure_log.is_file():
            raise BackupError("Erasure log must be a regular file.")
        archived_files.add("erasure-log.jsonl")
    _validate_snapshot_document_paths(document_filepaths, data_dir, archived_files)
    salt = os.urandom(_SALT_BYTES)
    nonce = os.urandom(_NONCE_BYTES)
    header = _MAGIC + _VERSION + salt + nonce
    encryptor = Cipher(
        algorithms.AES(_derive_key(passphrase, salt)), modes.GCM(nonce)
    ).encryptor()
    encryptor.authenticate_additional_data(header)
    hashes = {"accountiq.db": hashlib.sha256(database).hexdigest()}
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".partial", dir=destination.parent
    )
    temporary = Path(temporary_name)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as output:
            output.write(header)
            writer = _EncryptingWriter(output, encryptor)
            with tarfile.open(fileobj=writer, mode="w|gz", format=tarfile.PAX_FORMAT) as archive:
                database_info = tarfile.TarInfo("accountiq.db")
                database_info.size = len(database)
                database_info.mode = 0o600
                database_info.mtime = 0
                archive.addfile(database_info, io.BytesIO(database))
                for path in source_paths:
                    if path.is_dir():
                        _add_directory(archive, data_dir, path)
                    else:
                        _add_file(archive, data_dir, path, hashes)
                if erasure_log.exists():
                    _add_file(archive, data_dir, erasure_log, hashes)
                _validate_document_hashes(document_hashes, data_dir, hashes)
                manifest = {
                    "format": "accountiq-private-pilot-backup-v1",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "restore_data_path": str(data_dir),
                    "database_relative_path": database_relative_path.as_posix(),
                    "files": hashes,
                    "note": "Encrypted private material. Stop uploads and report generation during backup.",
                }
                manifest_bytes = json.dumps(manifest, sort_keys=True, indent=2).encode("utf-8")
                manifest_info = tarfile.TarInfo("manifest.json")
                manifest_info.size = len(manifest_bytes)
                manifest_info.mode = 0o600
                manifest_info.mtime = 0
                archive.addfile(manifest_info, io.BytesIO(manifest_bytes))
            output.write(encryptor.finalize())
            output.write(encryptor.tag)
            output.flush()
            os.fsync(output.fileno())
        # A hard link publishes the finished file atomically without replacing
        # a destination that appeared while the backup was being written.
        os.link(temporary, destination)
        temporary.unlink()
        return len(hashes)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def _validate_manifest(
    manifest_path: Path,
    payload: Path,
    target_dir: Path,
    *,
    allow_unrecorded_restore_path: bool = False,
    expected_database_path: Path | None = None,
) -> dict:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise BackupError("Backup manifest is missing or invalid.") from None
    if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), dict):
        raise BackupError("Backup manifest is missing its file hash list.")
    recorded_path = manifest.get("restore_data_path")
    if recorded_path in (None, "") and allow_unrecorded_restore_path:
        source_data_dir = target_dir
    else:
        try:
            raw_stored_path = Path(recorded_path).expanduser()
            if not raw_stored_path.is_absolute():
                raise ValueError("restore path must be absolute")
            source_data_dir = raw_stored_path.resolve()
        except (OSError, RuntimeError, TypeError, ValueError):
            raise BackupError("Backup manifest has an invalid restore path.") from None
    if source_data_dir == Path("/"):
        raise BackupError("Backup manifest has an invalid root data path.")
    manifest["restore_data_path"] = str(source_data_dir)

    try:
        database_relative_path = validate_database_relative_path(
            manifest.get("database_relative_path", "accountiq.db")
        )
    except BackupError:
        raise
    if expected_database_path is not None:
        try:
            expected_relative_path = validate_database_relative_path(
                expected_database_path.resolve().relative_to(target_dir).as_posix()
            )
        except ValueError:
            raise BackupError("Configured pilot database must remain inside the private data directory.") from None
        if expected_relative_path != database_relative_path:
            raise BackupError(
                "Configured pilot database path does not match the path recorded in this backup."
            )

    declared = manifest["files"]
    safe_hashes: dict[str, str] = {}
    for name, digest in declared.items():
        safe_name = _relative_member(name).as_posix()
        if safe_name == "manifest.json" or safe_name in safe_hashes:
            raise BackupError("Backup manifest contains a duplicate or invalid file entry.")
        if not isinstance(digest, str) or len(digest) != 64 or any(
            char not in "0123456789abcdef" for char in digest.lower()
        ):
            raise BackupError("Backup manifest contains an invalid SHA-256 digest.")
        safe_hashes[safe_name] = digest.lower()
    if "accountiq.db" not in safe_hashes:
        raise BackupError("Backup manifest does not include accountiq.db.")

    actual_files: set[str] = set()
    for path in payload.rglob("*"):
        if path.is_symlink():
            raise BackupError("Refusing to restore a symlink from a backup.")
        if path.is_file():
            actual_files.add(path.relative_to(payload).as_posix())
    if actual_files != set(safe_hashes) | {"manifest.json"}:
        raise BackupError("Backup contents do not match the manifest file list.")
    for name, expected in safe_hashes.items():
        actual = _sha256_file(payload / name)
        if actual != expected:
            raise BackupError(f"Backup hash verification failed for {name}.")
    _check_sqlite(payload / "accountiq.db")
    try:
        with closing(sqlite3.connect(payload / "accountiq.db")) as db:
            document_hashes = _sqlite_document_hashes(db)
        _validate_document_hashes(document_hashes, source_data_dir, safe_hashes)
    except sqlite3.Error as error:
        raise BackupError(f"Could not verify recorded upload hashes: {error}") from None
    return manifest


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_sqlite(path: Path) -> None:
    try:
        with closing(sqlite3.connect(path)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise BackupError("Restored SQLite database failed its integrity check.")
    except sqlite3.Error as error:
        raise BackupError(f"Restored SQLite database could not be opened: {error}") from None


def _copy_member(archive: tarfile.TarFile, member: tarfile.TarInfo, payload: Path) -> None:
    member_path = _relative_member(member.name)
    destination = payload.joinpath(*member_path.parts)
    if member.isdir():
        destination.mkdir(parents=True, exist_ok=True, mode=0o700)
        return
    if not member.isfile() or member.size < 0:
        raise BackupError("Backup contains a link, special file, or invalid file entry.")
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if destination.exists():
        raise BackupError("Backup contains duplicate file paths.")
    source = archive.extractfile(member)
    if source is None:
        raise BackupError("Backup contains an unreadable file entry.")
    with source, destination.open("xb") as output:
        shutil.copyfileobj(source, output, length=_CHUNK_BYTES)
    destination.chmod(0o600)


def _extract_encrypted_archive(archive_path: Path, payload: Path, passphrase: str) -> None:
    if archive_path.is_symlink() or not archive_path.is_file():
        raise BackupError("Encrypted backup must be a regular file, not a symlink.")
    size = archive_path.stat().st_size
    if size < _HEADER_BYTES + _TAG_BYTES + 1:
        raise BackupError("Encrypted backup is incomplete.")
    archive_tar = payload.parent / "verified-archive.tar.gz"
    try:
        with archive_path.open("rb") as encrypted, archive_tar.open("xb") as plaintext:
            archive_tar.chmod(0o600)
            header = encrypted.read(_HEADER_BYTES)
            if len(header) != _HEADER_BYTES or header[:len(_MAGIC)] != _MAGIC or header[len(_MAGIC):len(_MAGIC) + 1] != _VERSION:
                raise BackupError("Encrypted backup format is unsupported or invalid.")
            offset = len(_MAGIC) + len(_VERSION)
            salt = header[offset:offset + _SALT_BYTES]
            nonce = header[offset + _SALT_BYTES:]
            encrypted_size = size - _HEADER_BYTES - _TAG_BYTES
            encrypted.seek(size - _TAG_BYTES)
            tag = encrypted.read(_TAG_BYTES)
            encrypted.seek(_HEADER_BYTES)
            decryptor = Cipher(
                algorithms.AES(_derive_key(passphrase, salt)), modes.GCM(nonce, tag)
            ).decryptor()
            decryptor.authenticate_additional_data(header)
            remaining = encrypted_size
            while remaining:
                chunk = encrypted.read(min(_CHUNK_BYTES, remaining))
                if not chunk:
                    raise BackupError("Encrypted backup ended before its authentication tag.")
                remaining -= len(chunk)
                plaintext.write(decryptor.update(chunk))
            # Do not inspect or extract decrypted bytes until GCM authenticates
            # the complete stream.
            plaintext.write(decryptor.finalize())
            plaintext.flush()
            os.fsync(plaintext.fileno())
    except InvalidTag:
        archive_tar.unlink(missing_ok=True)
        raise BackupError("Backup authentication failed; check the passphrase and file integrity.") from None
    except Exception:
        archive_tar.unlink(missing_ok=True)
        raise

    try:
        with tarfile.open(archive_tar, mode="r:gz") as archive:
            members = archive.getmembers()
            names = [_relative_member(member.name).as_posix() for member in members]
            if len(names) != len(set(names)):
                raise BackupError("Backup contains duplicate paths.")
            for member in members:
                _copy_member(archive, member, payload)
    except (tarfile.TarError, OSError, EOFError) as error:
        raise BackupError(f"Authenticated backup archive is invalid: {error}") from None
    finally:
        archive_tar.unlink(missing_ok=True)


def _copy_legacy_directory(source: Path, payload: Path) -> None:
    if source.is_symlink() or not source.is_dir():
        raise BackupError("Legacy backup must be a regular directory, not a symlink.")
    manifest_path = source / "manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise BackupError("Legacy backup manifest is missing.")
    for path in sorted(source.rglob("*")):
        if path == manifest_path:
            continue
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise BackupError("Legacy backup contains a symlink or special file.")
        relative = path.relative_to(source).as_posix()
        safe = _relative_member(relative)
        destination = payload.joinpath(*safe.parts)
        if path.is_dir():
            destination.mkdir(parents=True, exist_ok=True, mode=0o700)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            shutil.copyfile(path, destination)
            destination.chmod(0o600)
    shutil.copyfile(manifest_path, payload / "manifest.json")
    (payload / "manifest.json").chmod(0o600)


def verify_encrypted_backup(source: Path, scratch_dir: Path, passphrase: str) -> dict:
    """Verify a read-back copy without installing or changing a live store.

    Plaintext exists briefly in a private scratch directory. The caller must
    choose an approved encrypted volume and account for interrupted cleanup.
    """
    raw_source = source.expanduser()
    raw_scratch = scratch_dir.expanduser()
    if raw_source.is_symlink() or not raw_source.is_file():
        raise BackupError("Backup source must be a regular file, not a symlink.")
    if raw_scratch.is_symlink() or not raw_scratch.is_dir():
        raise BackupError("Verification scratch must be an existing private directory.")
    scratch = raw_scratch.resolve()
    permissions = scratch.stat()
    if stat.S_IMODE(permissions.st_mode) & 0o077 or (
        hasattr(os, "getuid") and permissions.st_uid != os.getuid()
    ):
        raise BackupError("Verification scratch must be owned by the operator with no group or other access.")
    with tempfile.TemporaryDirectory(prefix=".accountiq-verify-", dir=scratch) as temporary:
        staging = Path(temporary)
        staging.chmod(0o700)
        payload = staging / "payload"
        payload.mkdir(mode=0o700)
        _extract_encrypted_archive(raw_source, payload, passphrase)
        manifest = _validate_manifest(payload / "manifest.json", payload, scratch)
        original = Path(manifest["restore_data_path"])
        if scratch == original or original in scratch.parents:
            raise BackupError("Verification scratch must be outside the original pilot data directory.")
        # Check every stored source path against the extracted file set. Only
        # the disposable database is opened for this check.
        _rebase_document_filepaths(payload / "accountiq.db", payload, original, original)
        return {
            "created_at": manifest.get("created_at"),
            "file_count": len(manifest["files"]),
            "database_relative_path": manifest.get("database_relative_path", "accountiq.db"),
        }


def restore_backup(
    source: Path,
    data_dir: Path,
    passphrase: str | None = None,
    database_path: Path | None = None,
) -> dict:
    """Authenticate, verify, and restore a backup into its recorded empty path."""
    raw_source = source.expanduser()
    if raw_source.is_symlink():
        raise BackupError("Backup source must not be a symlink.")
    source = raw_source.resolve()
    raw_target = data_dir.expanduser()
    if raw_target.is_symlink():
        raise BackupError("Restore target must not be a symlink.")
    target = raw_target.resolve()
    raw_database_path = (database_path or target / "accountiq.db").expanduser()
    if raw_database_path.is_symlink():
        raise BackupError("Pilot database path must not be a symlink.")
    database_path = raw_database_path.resolve()
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise BackupError("Restore target must be new or an empty directory; preserve existing data separately.")
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    staging = Path(tempfile.mkdtemp(prefix=".accountiq-restore-", dir=target.parent))
    staging.chmod(0o700)
    payload = staging / "payload"
    payload.mkdir(mode=0o700)
    try:
        legacy_directory = source.is_dir()
        if legacy_directory:
            _copy_legacy_directory(source, payload)
        else:
            if passphrase is None:
                raise BackupError("Encrypted backup passphrase is required.")
            _extract_encrypted_archive(source, payload, passphrase)
        manifest = _validate_manifest(
            payload / "manifest.json",
            payload,
            target,
            allow_unrecorded_restore_path=legacy_directory,
            expected_database_path=database_path,
        )
        database_relative_path = validate_database_relative_path(
            manifest.get("database_relative_path", "accountiq.db")
        )
        archived_database = payload / "accountiq.db"
        restored_database = payload.joinpath(*database_relative_path.parts)
        if restored_database != archived_database:
            restored_database.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            os.replace(archived_database, restored_database)
        _rebase_document_filepaths(
            restored_database,
            payload,
            Path(manifest["restore_data_path"]),
            target,
        )
        (payload / "manifest.json").unlink()
        for path in sorted(payload.rglob("*"), reverse=True):
            if path.is_dir():
                path.chmod(0o700)
        if target.exists():
            target.rmdir()
        os.replace(payload, target)
        return manifest
    finally:
        shutil.rmtree(staging, ignore_errors=True)
