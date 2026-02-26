resource "aws_dynamodb_table" "products_table" {
  name           = "${local.prefix}-products"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "product_id"

  attribute {
    name = "product_id"
    type = "S"
  }

  tags = local.common_tags
}