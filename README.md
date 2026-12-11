~~~~markdown
# Multi-AZ VPC, Containerized Worker & CI/CD Pipeline

Provisions a Multi-AZ VPC (`10.0.0.0/16`) with public and private subnets, route tables, and an S3 Gateway VPC Endpoint via Terraform, packages the Python order consumer in a non-root Docker image, and runs automated `pytest` and Terraform checks in GitHub Actions.

## Architecture & Cost Trade-Offs

* **Multi-AZ VPC (`10.0.0.0/16`):** Segregates traffic across `us-east-1a` and `us-east-1b`:
  * **Public Subnets:** `10.0.1.0/24` and `10.0.2.0/24` with a default route (`0.0.0.0/0`) to the Internet Gateway (`igw`).
  * **Private Subnets:** `10.0.11.0/24` and `10.0.12.0/24` with no direct inbound internet route.
* **S3 Gateway VPC Endpoint vs. NAT Gateway:**
  * Routing internal S3 traffic through a **Gateway VPC Endpoint** adds a route-table entry over AWS's internal backbone with **$0 hourly fee** and **$0 data-processing cost**.
  * Using a **NAT Gateway** for S3 traffic incurs both an hourly gateway charge and per-GB data processing fees on every object read/write.

## Repository Structure

```text
vpc-docker-cicd-pipeline/
├── vpc.tf                   # VPC, IGW, public/private subnets, route tables, S3 Gateway endpoint
├── outputs.tf               # Exported VPC, subnet, and S3 endpoint IDs
├── worker/
│   ├── consumer.py          # Idempotent S3 + DynamoDB order consumer
│   └── requirements.txt     # Python dependencies (boto3, pytest)
├── tests/
│   └── test_pipeline.py     # Pytest integration tests against emulator
├── Dockerfile               # Slim Python 3.12 image running as non-root user (appuser)
├── .github/workflows/ci.yml # Terraform fmt/validate, Docker build, and pytest CI
├── .gitignore               # Ignores state files, provider cache, and test/cache artifacts
└── README.md
```

## Local Setup & Verification

```bash
# 1. Provision VPC & S3 Gateway VPC Endpoint
source ~/emulator-env.sh
terraform init
terraform validate
terraform apply -auto-approve
terraform output

# 2. Build the Docker worker image
docker build -t order-worker-test .

# 3. Run the pytest test suite
PYTHONPATH=. pytest -v tests/test_pipeline.py
```

## CI/CD Pipeline

On pushes and pull requests to `main`, `.github/workflows/ci.yml` executes:

1. `terraform fmt -check`, `terraform init -backend=false`, and `terraform validate`
2. `docker build -t order-worker:ci .`
3. `pytest` verification against the test environment
~~~~
