resource "aws_s3_bucket" "product_updates" {
    bucket  = "${local.prefix}-updates-bucket"
    tags    = local.common_tags
}

resource "aws_s3_bucket_notification" "bucket_notification" {
    bucket = aws_s3_bucket.product_updates.id

    lambda_function {
        lambda_function_arn = aws_lambda_function.first_lambda.arn
        events              = ["s3:ObjectCreated:*"]
    }

    depends_on = [aws_lambda_permission.first_lambda_permission]
}