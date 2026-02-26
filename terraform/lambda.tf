data "archive_file" "lambda1_zip" {
  type        = "zip"
  source_file = "${var.lambda_src_path}/first-lambda.py"
  output_path = "${path.module}/.terraform/tmp/first-lambda.zip"
}

resource "aws_cloudwatch_log_group" "first_lambda_logs" {
  name              = "/aws/lambda/${local.prefix}-first-processing"
  retention_in_days = 14
  tags              = local.common_tags
}

resource "aws_lambda_function" "first_lambda" {
  filename         = data.archive_file.lambda1_zip.output_path
  function_name    = "${local.prefix}-first-processing"
  role             = aws_iam_role.first_lambda_role.arn
  handler          = "first-lambda.handler"
  runtime          = "python3.9"
  source_code_hash = data.archive_file.lambda1_zip.output_base64sha256

  environment {
    variables = {
      SQS_QUEUE_URL = aws_sqs_queue.product_queue.url
    }
  }

  depends_on = [aws_cloudwatch_log_group.first_lambda_logs]
}

resource "aws_lambda_permission" "first_lambda_permission" {
  statement_id  = "AllowExecutionFromS3Bucket"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.first_lambda.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.product_updates.arn
}

data "archive_file" "lambda2_zip" {
  type        = "zip"
  source_file = "${var.lambda_src_path}/second-lambda.py"
  output_path = "${path.module}/.terraform/tmp/second-lambda.zip"
}

resource "aws_cloudwatch_log_group" "second_lambda_logs" {
  name              = "/aws/lambda/${local.prefix}-second-processing"
  retention_in_days = 14
  tags              = local.common_tags
}

resource "aws_lambda_function" "second_lambda" {
  filename         = data.archive_file.lambda2_zip.output_path
  function_name    = "${local.prefix}-second-processing"
  role             = aws_iam_role.second_lambda_role.arn
  handler          = "second-lambda.handler"
  runtime          = "python3.9"
  source_code_hash = data.archive_file.lambda2_zip.output_base64sha256
  timeout          = 30 
  memory_size      = 256

  environment {
    variables = {
      TABLE_NAME = aws_dynamodb_table.products_table.name
    }
  }

  depends_on = [aws_cloudwatch_log_group.second_lambda_logs]
}

resource "aws_lambda_event_source_mapping" "sqs_trigger" {
  event_source_arn = aws_sqs_queue.product_queue.arn
  function_name    = aws_lambda_function.second_lambda.arn
  batch_size       = 10
}