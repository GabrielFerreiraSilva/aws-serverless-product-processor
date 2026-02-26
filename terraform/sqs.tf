resource "aws_sqs_queue" "product_queue" {
    name = "${local.prefix}-product-queue"
    tags = local.common_tags
}