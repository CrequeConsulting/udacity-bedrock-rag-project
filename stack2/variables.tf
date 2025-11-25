variable "aurora_arn" {
  description = "ARN of the Aurora Serverless cluster"
  type        = string
}

variable "rds_secret_arn" {
  description = "ARN of the RDS secret"
  type        = string
}

variable "s3_bucket_name" {
  description = "S3 bucket name for KB"
  type        = string
}

variable "vpc_id" {
  description = "VPC ID"
  type        = string
}

variable "aurora_secret_arn" {
  description = "Secret ARN for Aurora credentials"
  type        = string
}

variable "s3_bucket_arn" {
  description = "ARN of the S3 bucket"
  type        = string
}

