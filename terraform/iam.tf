data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "first_lambda_role" {
  name               = "${local.prefix}-first-lambda-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
  tags               = local.common_tags
}

data "aws_iam_policy_document" "first_lambda_policy_doc" {
  statement {
    actions   = ["sqs:SendMessage"]
    resources = [aws_sqs_queue.product_queue.arn]
  }
  
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.first_lambda_logs.arn}:*"]
  }
}

resource "aws_iam_role_policy" "first_lambda_policy" {
  name   = "${local.prefix}-first-lambda-policy"
  role   = aws_iam_role.first_lambda_role.id
  policy = data.aws_iam_policy_document.first_lambda_policy_doc.json
}

resource "aws_iam_role" "second_lambda_role" {
  name               = "${local.prefix}-second-lambda-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
  tags               = local.common_tags
}

data "aws_iam_policy_document" "second_lambda_policy_doc" {
  statement {
    actions   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"]
    resources = [aws_sqs_queue.product_queue.arn]
  }
  statement {
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.product_updates.arn}/*"]
  }
  statement {
    actions   = ["dynamodb:PutItem"]
    resources = [aws_dynamodb_table.products_table.arn]
  }
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.second_lambda_logs.arn}:*"]
  }
}

resource "aws_iam_role_policy" "second_lambda_policy" {
  name   = "${local.prefix}-second-lambda-policy"
  role   = aws_iam_role.second_lambda_role.id
  policy = data.aws_iam_policy_document.second_lambda_policy_doc.json
}