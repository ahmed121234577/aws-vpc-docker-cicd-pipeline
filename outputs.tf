output "vpc_id" {
  value       = aws_vpc.main.id
  description = "VPC identifier"
}

output "public_subnet_ids" {
  value       = [aws_subnet.public_a.id, aws_subnet.public_b.id]
  description = "Public subnet IDs across AZs"
}

output "private_subnet_ids" {
  value       = [aws_subnet.private_a.id, aws_subnet.private_b.id]
  description = "Private subnet IDs across AZs"
}

output "s3_gateway_endpoint_id" {
  value       = aws_vpc_endpoint.s3_gateway.id
  description = "S3 Gateway VPC Endpoint ID attached to private route table"
}
