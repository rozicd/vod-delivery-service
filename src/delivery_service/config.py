from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    service_name: str = "delivery-service"
    environment: str = "local"

    # AWS / local emulation (LocalStack). No DynamoDB — this service owns no
    # metadata of its own, it resolves everything by asking catalog-service.
    aws_region: str = "eu-central-1"
    aws_endpoint_url: str | None = "http://localstack:4566"
    aws_access_key_id: str = "test"
    aws_secret_access_key: str = "test"

    # Shared with upload-service/transcoding-service — used only to generate
    # presigned URLs for content/renditions, never written to.
    s3_bucket_name: str = "upload-service-media"
    presigned_url_expires_in_seconds: int = 3600

    # The host that ends up embedded (and SigV4-signed) in a presigned URL's
    # hostname is whatever endpoint_url the signing client was built with.
    # aws_endpoint_url above ("localstack", the docker-compose network
    # hostname) is right for this service's own network calls (head_bucket
    # in the health check) but wrong for a presigned URL: the browser that
    # actually fetches it runs on the host machine, which can't resolve
    # "localstack" at all. Because generate_presigned_url signs locally and
    # never contacts the endpoint, a second client built with this
    # public/host-reachable endpoint works fine for presigning even though
    # it's unreachable from inside this service's own container — see
    # clients/aws.py::get_presign_s3_client. Don't presign with the plain
    # get_s3_client() — the resulting URL will be unusable by any browser.
    public_s3_endpoint_url: str = "http://localhost:4566"

    # catalog-service is a synchronous, read-time dependency (not an async
    # event integration) — see root CLAUDE.md's Inter-Service Communication
    # Convention. Internal docker-compose hostname:port, not the host-mapped
    # 8001.
    catalog_service_base_url: str = "http://catalog-service:8000"
    catalog_service_timeout_seconds: float = 2.0

    # OpenTelemetry
    otel_exporter_otlp_endpoint: str = "http://jaeger:4317"
    otel_metrics_port: int = 9464


settings = Settings()
