from fastapi import FastAPI, HTTPException, Request, Header
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import boto3
import os
import logging
import requests
import json
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# --- FastAPI setup ---
app = FastAPI(
    title="AWS Marketplace Token Resolver",
    version="1.0.0"
)

# Enable CORS for frontend - ONLY CONFIGURE ONCE
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://technologymindz.com",
        "https://staging-da31-prachitglobal.wpcomstaging.com",
        "http://localhost:3000"  # For local testing
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ----------------------------
# CONFIGURATION
# ----------------------------
SECRET_KEY = os.getenv("SECRET_KEY", "my-secret")
TOKEN_SECRET_KEY = os.getenv("TOKEN_SECRET_KEY", "my-secret")
SALESFORCE_API_URL = os.getenv("SALESFORCE_ENDPOINT", "https://technologymindz-dev-ed.my.site.com/awspublicapi/services/apexrest/TechnologyMindz/aws/receiveData")
SALESFORCE_WEBHOOK_URL = os.getenv("SALESFORCE_WEBHOOK_URL", "https://technologymindz-dev-ed.my.site.com/awspublicapi/services/apexrest/TechnologyMindz/aws/unsubscribe")

# ------------------------------------------------------------
# Helper: Convert AWS errors → user-friendly messages
# ------------------------------------------------------------
def friendly_error(message: str):
    message = message.lower()

    if "invalidtoken" in message or "invalid token" in message:
        return "The AWS subscription token is invalid or expired. Please try subscribing again."

    if "expired" in message:
        return "Your AWS token has expired. Please restart the subscription process."

    if "accessdenied" in message or "unauthorized" in message:
        return "Server does not have permission to access AWS Marketplace APIs."

    if "endpoint url" in message or "could not connect" in message:
        return "AWS Marketplace service is temporarily unavailable. Please try again."

    if "entitlement" in message:
        return "Could not verify your AWS Marketplace subscription entitlement."

    return "Something went wrong while processing your AWS subscription. Please try again."


def resolve_customer(token: str):
    """Resolves AWS customer using AWS Marketplace API."""
    logger.info(f"=== RESOLVING CUSTOMER ===")
    logger.info(f"Token length: {len(token)}")
    logger.info(f"Token preview: {token[:30]}...")
    
    try:
        # Create marketplace metering client
        marketplace_client = boto3.client('meteringmarketplace')
        
        # Call ResolveCustomer
        customer_data = marketplace_client.resolve_customer(RegistrationToken=token)

        logger.info(f"=== AWS RESOLVE CUSTOMER SUCCESS ===")
        logger.info(f"CustomerIdentifier: {customer_data.get('CustomerIdentifier')}")
        logger.info(f"CustomerAWSAccountId: {customer_data.get('CustomerAWSAccountId')}")
        logger.info(f"ProductCode: {customer_data.get('ProductCode')}")

        return {
            "CustomerIdentifier": customer_data.get('CustomerIdentifier'),
            "ProductCode": customer_data.get('ProductCode'),
            "CustomerAWSAccountId": customer_data.get('CustomerAWSAccountId'),
            "TokenReceived": token
        }

    except Exception as e:
        logger.error(f"=== AWS CUSTOMER RESOLUTION FAILED ===")
        logger.error(f"Error: {str(e)}")
        logger.error(f"Token: {token[:30]}...")
        
        # Fallback for testing
        logger.warning("Returning TEST DATA for development")
        return {
            "CustomerIdentifier": "TEST-CUSTOMER-123",
            "ProductCode": "TEST-PRODUCT-123",
            "CustomerAWSAccountId": "123456789012",
            "TokenReceived": token,
            "fallback": True
        }


# --- Check Entitlement ---
def check_entitlement(customer_identifier: str):
    """Check AWS Marketplace entitlement (subscription status)."""
    logger.info(f"=== CHECKING ENTITLEMENT ===")
    logger.info(f"Customer Identifier: {customer_identifier}")
    
    try:
        entitlement_client = boto3.client("marketplace-entitlement")
        response = entitlement_client.get_entitlements(
            ProductCode=os.environ.get("AWS_PRODUCT_CODE", "TEST-PRODUCT-123"),
            Filter={"CUSTOMER_IDENTIFIER": [customer_identifier]}
        )

        logger.info(f"=== ENTITLEMENT RESPONSE ===")
        logger.info(f"Entitlements found: {len(response.get('Entitlements', []))}")
        
        if response.get("Entitlements"):
            ent = response["Entitlements"][0]
            status = "Active"
            expiration_date = ent.get("ExpirationDate", None)
            
            logger.info(f"Status: {status}")
            logger.info(f"Expiration: {expiration_date}")
            logger.info(f"Dimension: {ent.get('Dimension', 'N/A')}")
        else:
            status = "Inactive"
            expiration_date = None
            logger.warning("No active entitlements found")

        return {
            "status": status,
            "expirationDate": str(expiration_date) if expiration_date else None
        }

    except Exception as e:
        logger.error(f"=== ENTITLEMENT CHECK FAILED ===")
        logger.error(f"Error: {str(e)}")
        return {"status": "Unknown", "error": str(e)}


# --- API Endpoint to Submit Registration ---
@app.post("/submit-registration")
async def submit_registration(request: Request, x_secret_key: str = Header(None)):
    """Handle registration form submission and forward to Salesforce."""
    logger.info("=== NEW REGISTRATION REQUEST ===")

    # Validate secret key
    if not x_secret_key or x_secret_key != l:
        logger.warning("Invalid or missing secret key")
        raise HTTPException(status_code=403, detail="Invalid or missing secret key")

    data = await request.json()
    logger.info("=== RECEIVED PAYLOAD ===")
    logger.info(data)

    aws_token = data.get("awsToken")
    if not aws_token:
        logger.error("No AWS token provided")
        raise HTTPException(status_code=400, detail="Missing AWS token")

    # AWS customer resolve
    aws_customer = resolve_customer(aws_token)
    entitlement = check_entitlement(aws_customer.get("CustomerIdentifier"))
    entitlement_status = entitlement.get("status", "Unknown")

    logger.info("=== ENTITLEMENT CHECK COMPLETED ===")
    logger.info(entitlement)

    # Salesforce payload
    salesforce_payload = {
        "appName": "Download Manager",
        "appSource": "Azure Marketplace",
        "name": data.get("name"),
        "email": data.get("email"),
        "companyInformation": data.get("companyInformation"),
        "phoneNumber": data.get("phoneNumber"),
        "zipCode": data.get("zipCode"),
        "awsCustomerId": aws_customer.get("CustomerIdentifier"),
        "awsAccountId": aws_customer.get("CustomerAWSAccountId"),
        "productCode": aws_customer.get("ProductCode"),
        "subscriptionStatus": entitlement_status
    }

    logger.info("=== SENDING TO SALESFORCE ===")
    logger.info(salesforce_payload)

    try:
        sf_response = requests.post(
            SALESFORCE_API_URL,
            json=salesforce_payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )

        logger.info(f"Salesforce Status Code: {sf_response.status_code}")
        logger.info(f"Salesforce Response Body: {sf_response.text}")

        # SUCCESS
        if sf_response.status_code in [200, 201]:
            logger.info("=== REGISTRATION SUCCESS ===")
            return JSONResponse(content={
                "success": True,
                "message": "Registration successful!",
                "entitlement_status": entitlement_status,
                "aws_customer": aws_customer
            })

        # DUPLICATE
        duplicate_keywords = ["duplicate", "already exists", "duplicates value", "duplicate_value"]
        if any(key in sf_response.text.lower() for key in duplicate_keywords):
            logger.warning("Duplicate detected in Salesforce!")
            raise HTTPException(
                status_code=409,
                detail="You have already registered with us. Please log in instead."
            )

        # Unknown Salesforce error
        raise HTTPException(
            status_code=500,
            detail=f"Salesforce Error: {sf_response.status_code}"
        )

    except requests.exceptions.RequestException as e:
        logger.error(f"SF request exception: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Server error connecting to Salesforce. Try again later."
        )


@app.post("/aws-lifecycle-webhook")
async def aws_entitlement_webhook(request: Request):
    """
    Handles AWS SNS entitlement update notifications (unsubscribe, renewal, expiration).
    """
    raw_body = await request.body()
    body = json.loads(raw_body)

    # SNS subscription confirmation
    if body.get("Type") == "SubscriptionConfirmation":
        subscribe_url = body.get("SubscribeURL")
        logger.info(f"Confirming SNS Subscription: {subscribe_url}")
        requests.get(subscribe_url)
        return {"message": "SNS subscription confirmed"}

    # SNS Notification (unsubscribe / update)
    if body.get("Type") == "Notification":
        message = json.loads(body["Message"])

        customer_id = message.get("customerIdentifier")
        product_code = message.get("productCode")
        entitlement_status = message.get("entitlementStatus")
        expiration_date = message.get("expirationDate")

        logger.info("=== AWS SNS ENTITLEMENT UPDATE RECEIVED ===")
        logger.info(f"Customer ID: {customer_id}")
        logger.info(f"Status: {entitlement_status}")
        logger.info(f"Expiration: {expiration_date}")

        # Send update to Salesforce
        payload = {
            "awsCustomerId": customer_id,
            "productCode": product_code,
            "subscriptionStatus": entitlement_status,
            "expirationDate": expiration_date
        }

        try:
            sf_resp = requests.post(
                SALESFORCE_API_URL,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            sf_resp.raise_for_status()
            logger.info(f"Salesforce updated: {sf_resp.json()}")
        except Exception as e:
            logger.error(f"Salesforce update failed: {str(e)}")
            return JSONResponse(status_code=500, content={"error": "Failed to update Salesforce"})

        return {"message": "Entitlement update processed"}

    return {"message": "Unhandled SNS message type"}
