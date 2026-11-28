variable "enable_snowflake_rag" {
  description = "Land the RAG documents in S3 and create the IAM role for the Snowflake storage integration"
  type        = bool
  default     = false
}

variable "snowflake_iam_user_arn" {
  description = "STORAGE_AWS_IAM_USER_ARN from DESC INTEGRATION WM_S3_DOCS (empty until the Snowflake integration exists)"
  type        = string
  default     = ""
}

variable "snowflake_external_id" {
  description = "STORAGE_AWS_EXTERNAL_ID from DESC INTEGRATION WM_S3_DOCS (empty until the Snowflake integration exists)"
  type        = string
  default     = ""
}
