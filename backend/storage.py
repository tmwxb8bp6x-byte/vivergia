from pathlib import Path
from typing import BinaryIO

from .config import S3_BUCKET, S3_ENDPOINT_URL, S3_REGION, STORAGE_BACKEND, STORAGE_DIR


class LocalStorage:
    def __init__(self, root: Path = STORAGE_DIR) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def declaration_dir(self, dichiarazione_id: int) -> Path:
        path = self.root / "dichiarazioni" / str(dichiarazione_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def path(self, ref: str) -> Path:
        path = self.root / ref
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def ref_for(self, dichiarazione_id: int, filename: str) -> str:
        return str(Path("dichiarazioni") / str(dichiarazione_id) / filename)

    def save_upload(self, dichiarazione_id: int, filename: str, src: BinaryIO) -> str:
        ref = self.ref_for(dichiarazione_id, filename)
        dst = self.path(ref)
        with dst.open("wb") as f:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                f.write(chunk)
        return ref


class S3Storage:
    """Small object-storage adapter; local disk remains the default in dev."""

    def __init__(self, bucket: str, endpoint_url: str | None = None, region: str = "eu-central-1") -> None:
        if not bucket:
            raise ValueError("VIVERGIA_S3_BUCKET è obbligatorio quando STORAGE_BACKEND=s3")
        import boto3

        self.bucket = bucket
        self.client = boto3.client("s3", endpoint_url=endpoint_url, region_name=region)

    def ref_for(self, dichiarazione_id: int, filename: str) -> str:
        return str(Path("dichiarazioni") / str(dichiarazione_id) / filename)

    def save_upload(self, dichiarazione_id: int, filename: str, src: BinaryIO) -> str:
        ref = self.ref_for(dichiarazione_id, filename)
        self.client.upload_fileobj(src, self.bucket, ref)
        return ref

    def read_bytes(self, ref: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=ref)
        return response["Body"].read()

    def write_bytes(self, ref: str, data: bytes) -> None:
        self.client.put_object(Bucket=self.bucket, Key=ref, Body=data)


if STORAGE_BACKEND == "s3":
    storage = S3Storage(S3_BUCKET, S3_ENDPOINT_URL, S3_REGION)
else:
    storage = LocalStorage()
