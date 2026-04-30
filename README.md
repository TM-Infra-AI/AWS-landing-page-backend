# FastAPI AWS Marketplace Token Resolver

A streamlined FastAPI application that resolves AWS Marketplace registration tokens to customer information using the AWS Marketplace Metering API.

## Features

- **Single Endpoint**: POST `/resolve-customer` for token resolution
- **Secret Key Authentication**: Validates `X-Secret-Key` header for security
- **AWS Integration**: Real AWS Marketplace Metering API integration
- **Multiple Input Formats**: Supports JSON, form data, and URL-encoded data
- **Health Checks**: Basic health check endpoints
- **CORS Enabled**: Ready for web client integration

## Project Structure

```
.
├── main.py                 # FastAPI application
├── requirements.txt        # Python dependencies  
├── .env                   # Environment variables (local)
├── .gitignore             # Git ignore rules
└── README.md              # This file
```

## Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment Variables**:
   
   Update `.env` file:
   ```env
   SECRET_KEY=your-secret-key-here
   AWS_ACCESS_KEY_ID=your-aws-access-key-id
   AWS_SECRET_ACCESS_KEY=your-aws-secret-access-key
   AWS_DEFAULT_REGION=us-east-1
   ```
   
   Or set environment variables directly:
   ```bash
   export SECRET_KEY=your-secret-key-here
   export AWS_ACCESS_KEY_ID=your-aws-access-key-id
   export AWS_SECRET_ACCESS_KEY=your-aws-secret-access-key
   export AWS_DEFAULT_REGION=us-east-1
   ```

## Local Testing

1. **Start the application**:
   ```bash
   python main.py
   ```
   
   Or using uvicorn directly:
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

2. **Test the endpoint**:
   
   **JSON Format**:
   ```bash
   curl -X POST http://localhost:8000/resolve-customer \
     -H "Content-Type: application/json" \
     -H "X-Secret-Key: your-secret-key-here" \
     -d '{"x_amzn_marketplace_token": "test-token-123"}'
   ```
   
   **Form Data**:
   ```bash
   curl -X POST http://localhost:8000/resolve-customer \
     -H "X-Secret-Key: your-secret-key-here" \
     -d "x_amzn_marketplace_token=test-token-123"
   ```

3. **Health Check**:
   ```bash
   curl http://localhost:8000/health
   ```

## API Reference

### POST /resolve-customer

Resolves AWS marketplace customer information from a registration token.

**Headers**:
- `X-Secret-Key`: Required secret key for authentication
- `Content-Type`: application/json or application/x-www-form-urlencoded

**Request Body** (JSON format):
```json
{
  "x_amzn_marketplace_token": "your-token-here"
}
```

**Request Body** (Form-encoded format):
```
x_amzn_marketplace_token=your-token-here
```

**Responses**:

- **200 OK**: Success (Real AWS customer data)
  ```json
  {
    "status": "resolved",
    "aws_customer": {
      "CustomerIdentifier": "12345678-1234-1234-1234-123456789012",
      "ProductCode": "your-product-code",
      "CustomerAWSAccountId": "123456789012",
      "TokenReceived": "your-token-here"
    }
  }
  ```

- **400 Bad Request**: Missing token or AWS API error
- **401 Unauthorized**: Missing secret key
- **403 Forbidden**: Invalid secret key
- **500 Internal Server Error**: Server configuration error

### GET /

Root endpoint - returns API information.

### GET /health

Health check endpoint - returns service status.

## Deployment Options

### 1. Cloud Platforms

**Heroku**:
```bash
# Create Procfile
echo "web: uvicorn main:app --host 0.0.0.0 --port \$PORT" > Procfile

# Deploy
git add .
git commit -m "Deploy AWS token resolver"
heroku create your-app-name
git push heroku main

# Set environment variables
heroku config:set SECRET_KEY=your-secret-key
heroku config:set AWS_ACCESS_KEY_ID=your-aws-key
heroku config:set AWS_SECRET_ACCESS_KEY=your-aws-secret
heroku config:set AWS_DEFAULT_REGION=us-east-1
```

**Railway**:
```bash
# Install Railway CLI
npm install -g @railway/cli

# Deploy
railway login
railway init
railway up

# Set environment variables via Railway dashboard
```

**Azure Container Instances**:
```bash
# Build and push to ACR
az acr build --registry myregistry --image aws-resolver:latest .

# Deploy to ACI
az container create \
  --resource-group myResourceGroup \
  --name aws-resolver \
  --image myregistry.azurecr.io/aws-resolver:latest \
  --port 8000 \
  --environment-variables SECRET_KEY=your-secret AWS_ACCESS_KEY_ID=your-key
```

### 2. Docker Deployment

Create `Dockerfile`:
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:
```bash
docker build -t aws-resolver .
docker run -p 8000:8000 \
  -e SECRET_KEY=your-secret \
  -e AWS_ACCESS_KEY_ID=your-key \
  -e AWS_SECRET_ACCESS_KEY=your-secret \
  aws-resolver
```

## AWS Permissions Required

Your AWS credentials must have the following permissions:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "aws-marketplace:ResolveCustomer"
      ],
      "Resource": "*"
    }
  ]
}
```

## Security Notes

- Always use HTTPS in production
- Keep your secret key secure and rotate it regularly  
- Secure AWS credentials using IAM roles when possible
- Never commit AWS credentials to source control
- Consider implementing rate limiting for production use
- Use environment variables for all sensitive configuration
- Enable logging and monitoring for production deployments

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | Yes | Secret key for API authentication |
| `AWS_ACCESS_KEY_ID` | Yes* | AWS access key ID |
| `AWS_SECRET_ACCESS_KEY` | Yes* | AWS secret access key |
| `AWS_DEFAULT_REGION` | Yes | AWS region (e.g., us-east-1) |
| `AWS_PROFILE` | No | Alternative to access keys when using AWS profiles |

*Not required when using IAM roles or AWS profiles

## Migration from Original FastAPI

This simplified version removes:
- Session management
- Template rendering
- Static file serving  
- Salesforce integration
- Form submission endpoints

And adds:
- Real AWS Marketplace API integration
- Header-based authentication
- Health check endpoints
- Enhanced error handling
- Multiple input format support