from functools import lru_cache

import boto3
from botocore.config import Config

from delivery_service.config import settings

# Fail fast: this is used on the /health/ready path, which must not hang for
# boto3's much longer default timeouts if S3 is unreachable.
_BOTO_CONFIG = Config(connect_timeout=2, read_timeout=2, retries={"max_attempts": 1})


@lru_cache
def get_s3_client():
    """For this service's own network calls (health check's head_bucket) —
    endpoint_url is the docker-compose-internal LocalStack hostname. Do not
    use this to presign URLs handed back to a browser; see
    get_presign_s3_client below."""
    return boto3.client(
        "s3",
        region_name=settings.aws_region,
        endpoint_url=settings.aws_endpoint_url,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        config=_BOTO_CONFIG,
    )


@lru_cache
def get_presign_s3_client():
    """For generate_presigned_url only. Built with the host-reachable
    public_s3_endpoint_url, not aws_endpoint_url, so the hostname embedded
    (and SigV4-signed) in the resulting URL is one a browser on the host
    machine can actually resolve — "localstack" (aws_endpoint_url) only
    exists inside the docker-compose network. Safe to use an endpoint this
    service's own container can't reach: presigning signs locally and never
    contacts the endpoint, no network call happens. See config.py's
    public_s3_endpoint_url comment for the full reasoning."""
    return boto3.client(
        "s3",
        region_name=settings.aws_region,
        endpoint_url=settings.public_s3_endpoint_url,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        config=_BOTO_CONFIG,
    )
