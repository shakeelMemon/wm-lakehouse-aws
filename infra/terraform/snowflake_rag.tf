# ------------------------------------------------------------------ Snowflake Cortex RAG (optional)
# Lands the wealth-management documents in S3 and creates the IAM role that a Snowflake
# storage integration assumes to read them (no access keys).
#
# Two-step handshake with Snowflake:
#   1. enable_snowflake_rag = true, apply. Use the role ARN in ai_rag/sql/02_storage_integration.sql.
#   2. Copy STORAGE_AWS_IAM_USER_ARN and STORAGE_AWS_EXTERNAL_ID from DESC INTEGRATION into
#      snowflake_iam_user_arn / snowflake_external_id and apply again. Until then the role
#      trusts nobody outside this account.

locals {
  rag_enabled   = var.enable_snowflake_rag
  rag_prefix    = "documents/"
  rag_docs_dir  = "${local.repo_root}/ai_rag/documents"
  rag_trust_arn = var.snowflake_iam_user_arn != "" ? var.snowflake_iam_user_arn : "arn:${data.aws_partition.current.partition}:iam::${local.account_id}:root"
}

resource "aws_s3_object" "rag_documents" {
  for_each = local.rag_enabled ? setunion(fileset(local.rag_docs_dir, "*.pdf"), fileset(local.rag_docs_dir, "manifest.csv")) : toset([])

  bucket       = aws_s3_bucket.this["raw"].id
  key          = "${local.rag_prefix}${each.value}"
  source       = "${local.rag_docs_dir}/${each.value}"
  source_hash  = filemd5("${local.rag_docs_dir}/${each.value}") # etag is not an MD5 under SSE-KMS
  content_type = endswith(each.value, ".pdf") ? "application/pdf" : "text/csv"
}

data "aws_iam_policy_document" "snowflake_trust" {
  count = local.rag_enabled ? 1 : 0
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "AWS"
      identifiers = [local.rag_trust_arn]
    }
    condition {
      test     = "StringEquals"
      variable = "sts:ExternalId"
      values   = [var.snowflake_external_id != "" ? var.snowflake_external_id : "pending-snowflake-handshake"]
    }
  }
}

resource "aws_iam_role" "snowflake_docs" {
  count                = local.rag_enabled ? 1 : 0
  name                 = "${local.name}-snowflake-docs-reader"
  description          = "Assumed by the Snowflake storage integration WM_S3_DOCS to read ${local.rag_prefix} (read-only)"
  assume_role_policy   = data.aws_iam_policy_document.snowflake_trust[0].json
  max_session_duration = 3600
}

data "aws_iam_policy_document" "snowflake_docs" {
  count = local.rag_enabled ? 1 : 0
  statement {
    sid       = "ReadDocuments"
    actions   = ["s3:GetObject", "s3:GetObjectVersion"]
    resources = ["${aws_s3_bucket.this["raw"].arn}/${local.rag_prefix}*"]
  }
  statement {
    sid       = "ListDocumentsPrefix"
    actions   = ["s3:ListBucket", "s3:GetBucketLocation"]
    resources = [aws_s3_bucket.this["raw"].arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["${local.rag_prefix}*", "${local.rag_prefix}"]
    }
  }
  statement {
    sid       = "DecryptWithLakeKey"
    actions   = ["kms:Decrypt", "kms:DescribeKey"]
    resources = [aws_kms_key.lake.arn]
  }
}

resource "aws_iam_role_policy" "snowflake_docs" {
  count  = local.rag_enabled ? 1 : 0
  name   = "read-documents"
  role   = aws_iam_role.snowflake_docs[0].id
  policy = data.aws_iam_policy_document.snowflake_docs[0].json
}

output "snowflake_docs_role_arn" {
  description = "Use as STORAGE_AWS_ROLE_ARN in ai_rag/sql/02_storage_integration.sql"
  value       = try(aws_iam_role.snowflake_docs[0].arn, null)
}

output "documents_s3_url" {
  description = "Use as the stage URL and STORAGE_ALLOWED_LOCATIONS in Snowflake"
  value       = local.rag_enabled ? "s3://${aws_s3_bucket.this["raw"].id}/${local.rag_prefix}" : null
}
