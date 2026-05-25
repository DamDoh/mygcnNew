#!/usr/bin/env python3
"""
GCN Production Environment Setup Script
Automates the setup of production infrastructure and services
"""
import os
import sys
import json
import subprocess
import argparse
from pathlib import Path
from typing import Dict, Any


class ProductionSetup:
    """Handles production environment setup and configuration"""

    def __init__(self, environment: str = "production"):
        self.environment = environment
        self.project_root = Path(__file__).parent
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """Load production configuration"""
        config_file = self.project_root / "config" / f"{self.environment}.json"
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_file}")

        with open(config_file, 'r') as f:
            return json.load(f)

    def setup_infrastructure(self):
        """Set up cloud infrastructure using Terraform"""
        print("🚀 Setting up cloud infrastructure...")

        terraform_dir = self.project_root / "infrastructure" / "terraform"
        if not terraform_dir.exists():
            print("❌ Terraform directory not found")
            return False

        try:
            # Initialize Terraform
            subprocess.run(["terraform", "init"], cwd=terraform_dir, check=True)

            # Plan infrastructure changes
            subprocess.run(["terraform", "plan", "-out=tfplan"], cwd=terraform_dir, check=True)

            # Apply infrastructure changes
            subprocess.run(["terraform", "apply", "tfplan"], cwd=terraform_dir, check=True)

            print("✅ Infrastructure setup completed")
            return True

        except subprocess.CalledProcessError as e:
            print(f"❌ Infrastructure setup failed: {e}")
            return False

    def setup_kubernetes(self):
        """Set up Kubernetes cluster and deploy services"""
        print("🚀 Setting up Kubernetes cluster...")

        try:
            # Update kubeconfig
            cluster_name = self.config["kubernetes"]["cluster_name"]
            region = self.config["aws"]["region"]

            subprocess.run([
                "aws", "eks", "update-kubeconfig",
                "--region", region,
                "--name", cluster_name
            ], check=True)

            # Create namespaces
            namespaces = ["gcn-production", "monitoring", "ingress-nginx"]
            for ns in namespaces:
                subprocess.run([
                    "kubectl", "create", "namespace", ns,
                    "--dry-run=client", "-o", "yaml"
                ], capture_output=True)
                subprocess.run(["kubectl", "apply", "-f", "-"], input=f"apiVersion: v1\nkind: Namespace\nmetadata:\n  name: {ns}\n".encode())

            # Install NGINX Ingress Controller
            subprocess.run([
                "kubectl", "apply", "-f",
                "https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/aws/deploy.yaml"
            ], check=True)

            # Install cert-manager for SSL certificates
            subprocess.run([
                "kubectl", "apply", "-f",
                "https://github.com/cert-manager/cert-manager/releases/download/v1.12.0/cert-manager.yaml"
            ], check=True)

            print("✅ Kubernetes setup completed")
            return True

        except subprocess.CalledProcessError as e:
            print(f"❌ Kubernetes setup failed: {e}")
            return False

    def setup_monitoring(self):
        """Set up monitoring stack"""
        print("🚀 Setting up monitoring stack...")

        try:
            # Apply monitoring manifests
            monitoring_file = self.project_root / "k8s" / "monitoring-stack.yaml"
            subprocess.run([
                "kubectl", "apply", "-f", str(monitoring_file)
            ], check=True)

            print("✅ Monitoring setup completed")
            return True

        except subprocess.CalledProcessError as e:
            print(f"❌ Monitoring setup failed: {e}")
            return False

    def setup_databases(self):
        """Set up production databases"""
        print("🚀 Setting up production databases...")

        try:
            # MongoDB Atlas setup (if not using self-hosted)
            if self.config["database"]["provider"] == "atlas":
                print("📝 MongoDB Atlas setup required - visit https://cloud.mongodb.com")
                print("   - Create cluster")
                print("   - Set up database users")
                print("   - Configure network access")
                print("   - Get connection string")

            # Redis setup
            if self.config["redis"]["provider"] == "elasticache":
                print("📝 AWS ElastiCache setup required")
                print("   - Create Redis cluster")
                print("   - Configure security groups")
                print("   - Get endpoint URL")

            # Typesense setup
            print("📝 Typesense cluster setup required")
            print("   - Deploy Typesense nodes")
            print("   - Configure cluster settings")
            print("   - Set up API keys")

            print("✅ Database setup instructions provided")
            return True

        except Exception as e:
            print(f"❌ Database setup failed: {e}")
            return False

    def configure_secrets(self):
        """Configure production secrets"""
        print("🚀 Configuring production secrets...")

        try:
            # Create secrets from environment variables
            secrets = {
                "mongo-url": os.environ.get("MONGO_URL", ""),
                "redis-url": os.environ.get("REDIS_URL", ""),
                "jwt-secret": os.environ.get("JWT_SECRET", ""),
                "jwt-refresh-secret": os.environ.get("JWT_REFRESH_SECRET", ""),
                "stripe-secret-key": os.environ.get("STRIPE_SECRET_KEY", ""),
                "stripe-webhook-secret": os.environ.get("STRIPE_WEBHOOK_SECRET", ""),
                "resend-api-key": os.environ.get("RESEND_API_KEY", ""),
                "openai-api-key": os.environ.get("OPENAI_API_KEY", ""),
                "emergent-llm-key": os.environ.get("EMERGENT_LLM_KEY", ""),
                "typesense-api-key": os.environ.get("TYPESENSE_API_KEY", ""),
                "aws-access-key-id": os.environ.get("AWS_ACCESS_KEY_ID", ""),
                "aws-secret-access-key": os.environ.get("AWS_SECRET_ACCESS_KEY", "")
            }

            # Base64 encode secrets
            import base64
            encoded_secrets = {}
            for key, value in secrets.items():
                if value:
                    encoded_secrets[key] = base64.b64encode(value.encode()).decode()
                else:
                    print(f"⚠️  Warning: {key} not set")
                    encoded_secrets[key] = ""

            # Create Kubernetes secret
            secret_yaml = f"""
apiVersion: v1
kind: Secret
metadata:
  name: gcn-secrets
  namespace: gcn-production
type: Opaque
data:
"""

            for key, value in encoded_secrets.items():
                secret_yaml += f"  {key}: {value}\n"

            # Apply secret
            subprocess.run(["kubectl", "apply", "-f", "-"],
                         input=secret_yaml.encode(), check=True)

            print("✅ Secrets configured")
            return True

        except subprocess.CalledProcessError as e:
            print(f"❌ Secret configuration failed: {e}")
            return False

    def deploy_application(self):
        """Deploy GCN application to production"""
        print("🚀 Deploying GCN application...")

        try:
            # Apply production manifests
            manifests_file = self.project_root / "k8s" / "production-manifests.yaml"
            subprocess.run([
                "kubectl", "apply", "-f", str(manifests_file)
            ], check=True)

            # Wait for deployments to be ready
            print("⏳ Waiting for deployments to be ready...")
            subprocess.run([
                "kubectl", "wait", "--for=condition=available",
                "--timeout=600s", "deployment/gcn-backend", "-n", "gcn-production"
            ], check=True)

            subprocess.run([
                "kubectl", "wait", "--for=condition=available",
                "--timeout=300s", "deployment/gcn-frontend", "-n", "gcn-production"
            ], check=True)

            print("✅ Application deployment completed")
            return True

        except subprocess.CalledProcessError as e:
            print(f"❌ Application deployment failed: {e}")
            return False

    def run_health_checks(self):
        """Run production health checks"""
        print("🚀 Running production health checks...")

        try:
            # Check backend health
            result = subprocess.run([
                "curl", "-f", "https://api.gcn-platform.com/api/health"
            ], capture_output=True, timeout=30)

            if result.returncode != 0:
                print("❌ Backend health check failed")
                return False

            # Check frontend health
            result = subprocess.run([
                "curl", "-f", "https://app.gcn-platform.com"
            ], capture_output=True, timeout=30)

            if result.returncode != 0:
                print("❌ Frontend health check failed")
                return False

            print("✅ Health checks passed")
            return True

        except subprocess.TimeoutExpired:
            print("❌ Health checks timed out")
            return False
        except Exception as e:
            print(f"❌ Health checks failed: {e}")
            return False

    def setup_backup_system(self):
        """Set up automated backup system"""
        print("🚀 Setting up backup system...")

        try:
            # Database backup cron job
            backup_job = """
apiVersion: batch/v1beta1
kind: CronJob
metadata:
  name: database-backup
  namespace: gcn-production
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: mongo:6.0
            command: ["/bin/bash", "-c"]
            args:
            - |
              mongodump --host $MONGO_HOST --username $MONGO_USER --password $MONGO_PASS --db gcn_prod --out /backup
              aws s3 cp /backup s3://gcn-backups/database/$(date +%Y%m%d_%H%M%S)/ --recursive
            env:
            - name: MONGO_HOST
              valueFrom:
                secretKeyRef:
                  name: gcn-secrets
                  key: mongo-url
            - name: AWS_ACCESS_KEY_ID
              valueFrom:
                secretKeyRef:
                  name: gcn-secrets
                  key: aws-access-key-id
            - name: AWS_SECRET_ACCESS_KEY
              valueFrom:
                secretKeyRef:
                  name: gcn-secrets
                  key: aws-secret-access-key
          restartPolicy: OnFailure
"""

            # Apply backup job
            subprocess.run(["kubectl", "apply", "-f", "-"],
                         input=backup_job.encode(), check=True)

            print("✅ Backup system configured")
            return True

        except subprocess.CalledProcessError as e:
            print(f"❌ Backup system setup failed: {e}")
            return False

    def run_load_test(self):
        """Run load testing against production"""
        print("🚀 Running load tests...")

        try:
            # Install k6 if not present
            subprocess.run(["which", "k6"], capture_output=True, check=False)

            # Run load test
            load_test_file = self.project_root / "tests" / "load" / "production-load-test.js"
            if load_test_file.exists():
                subprocess.run([
                    "k6", "run",
                    "--vus", "100",
                    "--duration", "10m",
                    str(load_test_file)
                ], check=True)

                print("✅ Load tests completed")
                return True
            else:
                print("⚠️  Load test file not found, skipping")
                return True

        except subprocess.CalledProcessError as e:
            print(f"❌ Load tests failed: {e}")
            return False

    def create_production_config(self):
        """Create production configuration files"""
        print("🚀 Creating production configuration...")

        # Create production config file
        prod_config = {
            "environment": "production",
            "aws": {
                "region": "us-east-1",
                "account_id": os.environ.get("AWS_ACCOUNT_ID", "")
            },
            "kubernetes": {
                "cluster_name": "gcn-production",
                "region": "us-east-1"
            },
            "database": {
                "provider": "atlas",
                "cluster_name": "gcn-prod"
            },
            "redis": {
                "provider": "elasticache",
                "cluster_name": "gcn-redis-prod"
            },
            "search": {
                "provider": "typesense",
                "nodes": 3
            },
            "cdn": {
                "provider": "cloudfront",
                "distribution_id": ""
            },
            "monitoring": {
                "prometheus_enabled": True,
                "grafana_enabled": True,
                "alertmanager_enabled": True
            }
        }

        config_dir = self.project_root / "config"
        config_dir.mkdir(exist_ok=True)

        with open(config_dir / "production.json", 'w') as f:
            json.dump(prod_config, f, indent=2)

        print("✅ Production configuration created")
        return True


def main():
    parser = argparse.ArgumentParser(description="GCN Production Setup")
    parser.add_argument("--environment", default="production",
                       help="Environment to set up")
    parser.add_argument("--step", choices=[
        "all", "infra", "k8s", "monitoring", "databases",
        "secrets", "deploy", "health", "backup", "load-test", "config"
    ], default="all", help="Setup step to run")

    args = parser.parse_args()

    setup = ProductionSetup(args.environment)

    steps = {
        "config": setup.create_production_config,
        "infra": setup.setup_infrastructure,
        "k8s": setup.setup_kubernetes,
        "monitoring": setup.setup_monitoring,
        "databases": setup.setup_databases,
        "secrets": setup.configure_secrets,
        "deploy": setup.deploy_application,
        "health": setup.run_health_checks,
        "backup": setup.setup_backup_system,
        "load-test": setup.run_load_test,
    }

    if args.step == "all":
        # Run all steps in order
        step_order = ["config", "infra", "k8s", "monitoring", "databases",
                     "secrets", "deploy", "health", "backup", "load-test"]

        for step_name in step_order:
            print(f"\n{'='*50}")
            print(f"Running step: {step_name}")
            print('='*50)

            if not steps[step_name]():
                print(f"❌ Step {step_name} failed")
                sys.exit(1)

        print(f"\n🎉 Production setup completed successfully!")

    else:
        # Run specific step
        if not steps[args.step]():
            print(f"❌ Step {args.step} failed")
            sys.exit(1)


if __name__ == "__main__":
    main()