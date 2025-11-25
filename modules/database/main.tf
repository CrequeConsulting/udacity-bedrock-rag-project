# Generate a random master password
resource "random_password" "master_password" {
  length  = 16
  special = true
}

# Aurora Serverless v2 cluster
resource "aws_rds_cluster" "aurora_serverless" {
  cluster_identifier      = var.cluster_identifier
  engine                  = "aurora-postgresql"
  engine_mode             = "provisioned"

  # Let AWS pick a supported engine version (we don't set engine_version)
  # engine_version          = var.engine_version

  database_name           = var.database_name
  master_username         = var.master_username
  master_password         = random_password.master_password.result

  enable_http_endpoint    = true
  skip_final_snapshot     = true
  apply_immediately       = true

  allow_major_version_upgrade = true

  serverlessv2_scaling_configuration {
    max_capacity = var.max_capacity
    min_capacity = var.min_capacity
  }

  vpc_security_group_ids = [aws_security_group.aurora_sg.id]
  db_subnet_group_name   = aws_db_subnet_group.aurora.name
}

# Aurora instance (serverless)
resource "aws_rds_cluster_instance" "aurora_instance" {
  cluster_identifier = aws_rds_cluster.aurora_serverless.id
  instance_class     = "db.serverless"

  engine = aws_rds_cluster.aurora_serverless.engine
  # Do NOT set engine_version here; let it inherit from the cluster
  # engine_version = aws_rds_cluster.aurora_serverless.engine_version
}

# Subnet group for Aurora
resource "aws_db_subnet_group" "aurora" {
  name       = "${var.cluster_identifier}-subnet-group"
  subnet_ids = var.subnet_ids

  tags = {
    Name = "${var.cluster_identifier}-subnet-group"
  }
}

# Security group for Aurora
resource "aws_security_group" "aurora_sg" {
  name        = "${var.cluster_identifier}-sg"
  description = "Security group for Aurora Serverless"
  vpc_id      = var.vpc_id

  ingress {
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidr_blocks
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.cluster_identifier}-sg"
  }
}

# Store DB connection details in Secrets Manager
resource "aws_secretsmanager_secret" "aurora_secret" {
name = "${var.cluster_identifier}-db-secret"
}

resource "aws_secretsmanager_secret_version" "aurora_secret_version" {
  secret_id = aws_secretsmanager_secret.aurora_secret.id

  secret_string = jsonencode({
    username = aws_rds_cluster.aurora_serverless.master_username
    password = random_password.master_password.result
    engine   = aws_rds_cluster.aurora_serverless.engine
    host     = aws_rds_cluster.aurora_serverless.endpoint
    port     = 5432
    dbname   = aws_rds_cluster.aurora_serverless.database_name
  })
}

