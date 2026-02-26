variable "project_name" {
    description = "Nome do projeto"
    type        = string
    default     = "serverless-product"
}

variable "environment" {
    description = "Ambiente [dev, prod]"
    type        = string
    default     = "dev"
}

variable "aws_region" {
    description = "Região da AWS"
    type        = string
    default     = "us-east-1"
}

variable "use_localstack" {
    description = "Define se a infraestrutura será criada no LocalStack ou na AWS real"
    type        = bool
    default     = true
}

variable "lambda_src_path" {
    description = "Caminho para o código fonte das lambdas"
    type        = string
    default     = "../src/lambda"
}