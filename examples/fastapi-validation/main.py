"""FastAPI server with Swiss address validation for user registration."""

import os
import uuid
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from messages import negotiate_language, translate
from pydantic import BaseModel, EmailStr

from postal_address import Flag, PostalAddressClient, PostalAddressError

COUNTRY = os.getenv("POSTAL_COUNTRY", "ch")

app = FastAPI(
    title="Swiss Address API",
    description="User registration with Swiss address validation",
    version="1.0.0",
)

# Store users in memory (replace with database in production)
users_db: dict[str, dict[str, Any]] = {}


class AddressData(BaseModel):
    """Data model for Swiss address fields."""

    street: str
    house_number: str | None = None
    postal_code: str
    city: str


class UserRegistrationRequest(BaseModel):
    """Data model for user registration request."""

    email: EmailStr
    first_name: str
    last_name: str
    street: str
    house_number: str | None = None
    postal_code: str
    city: str


class AddressValidationResult(BaseModel):
    """Data model for Swiss address validation result."""

    status: str  # "valid", "invalid", or "error"
    normalized_street: str | None = None
    normalized_postal_code: str | None = None
    normalized_city: str | None = None
    message: str | None = None


class UserResponse(BaseModel):
    """Data model for user response."""

    user_id: str
    email: str
    first_name: str
    last_name: str
    street: str
    house_number: str | None
    postal_code: str
    city: str
    address_validation: AddressValidationResult


class AutocompleteResult(BaseModel):
    """Data model for address autocomplete result."""

    label: str
    street: str
    postal_code: str
    city: str


class AutocompleteResponse(BaseModel):
    """Data model for autocomplete response."""

    suggestions: list[AutocompleteResult]


def get_language(
    request: Request,
    response: Response,
    lang: Annotated[
        str | None, Query(description="Response language (en, de, fr, it, nl, cs, sk); overrides Accept-Language")
    ] = None,
) -> str:
    """Resolve the response language from ``?lang=`` or the Accept-Language header (default: en)."""
    language = negotiate_language(request.headers.get("accept-language"), lang)
    response.headers["Content-Language"] = language
    return language


Lang = Annotated[str, Depends(get_language)]


def get_api_client(lang: str = "en") -> PostalAddressClient:
    """Get configured Swiss address client."""
    api_key = os.getenv("RAPIDAPI_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail=translate("api_key_missing", lang),
        )
    try:
        return PostalAddressClient(country=COUNTRY, api_key=api_key)
    except PostalAddressError as exc:
        raise HTTPException(
            status_code=500,
            detail=translate("client_init_failed", lang, error=exc),
        ) from exc


def validate_swiss_address(address: AddressData, lang: str = "en") -> AddressValidationResult:
    """Validate a Swiss address using the API."""
    try:
        client = get_api_client(lang)
        result = client.validate_address(
            street=address.street,
            house_number=address.house_number,
            zip_code=address.postal_code,
            city=address.city,
        )

        if result.Flag in (Flag.IDENTICAL, Flag.CORRECTED):
            return AddressValidationResult(
                status="valid",
                normalized_street=result.Street or address.street,
                normalized_postal_code=result.Zipcode or address.postal_code,
                normalized_city=result.City or address.city,
                message=translate("address_valid", lang),
            )
        else:
            return AddressValidationResult(
                status="invalid",
                normalized_street=address.street,
                normalized_postal_code=address.postal_code,
                normalized_city=address.city,
                message=(
                    translate("address_invalid_reason", lang, reason=result.FlagText)
                    if result.FlagText
                    else translate("address_invalid", lang)
                ),
            )
    except PostalAddressError as exc:
        return AddressValidationResult(
            status="error",
            normalized_street=address.street,
            normalized_postal_code=address.postal_code,
            normalized_city=address.city,
            message=translate("validation_failed", lang, error=exc),
        )


@app.post("/register", response_model=UserResponse)
async def register_user(req: UserRegistrationRequest, lang: Lang) -> UserResponse:
    """Register a new user with Swiss address validation."""
    # Validate address
    address = AddressData(
        street=req.street,
        house_number=req.house_number,
        postal_code=req.postal_code,
        city=req.city,
    )
    validation = validate_swiss_address(address, lang)

    # Create user
    user_id = str(uuid.uuid4())
    user = {
        "user_id": user_id,
        "email": req.email,
        "first_name": req.first_name,
        "last_name": req.last_name,
        "street": validation.normalized_street or req.street,
        "house_number": req.house_number,
        "postal_code": validation.normalized_postal_code or req.postal_code,
        "city": validation.normalized_city or req.city,
        "address_validation": validation,
    }
    users_db[user_id] = user

    return UserResponse(
        user_id=user_id,
        email=req.email,
        first_name=req.first_name,
        last_name=req.last_name,
        street=validation.normalized_street or req.street,
        house_number=req.house_number,
        postal_code=validation.normalized_postal_code or req.postal_code,
        city=validation.normalized_city or req.city,
        address_validation=validation,
    )


@app.get("/autocomplete", response_model=AutocompleteResponse)
async def autocomplete_swiss_address(q: str, lang: Lang) -> AutocompleteResponse:
    """Get Swiss address suggestions for autocomplete."""
    if not q or len(q) < 2:
        return AutocompleteResponse(suggestions=[])

    try:
        client = get_api_client(lang)
        results = client.autocomplete(q)

        suggestions = []
        if isinstance(results, list):
            for item in results[:10]:  # Limit to 10 suggestions
                suggestion = AutocompleteResult(
                    label=item.Street,
                    street=item.Street,
                    postal_code=item.Zipcode,
                    city=item.City,
                )
                if suggestion.label:
                    suggestions.append(suggestion)

        return AutocompleteResponse(suggestions=suggestions)

    except PostalAddressError as exc:
        raise HTTPException(
            status_code=400,
            detail=translate("autocomplete_failed", lang, error=exc),
        ) from exc


@app.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: str, lang: Lang) -> UserResponse:
    """Get user registration details."""
    if user_id not in users_db:
        raise HTTPException(
            status_code=404,
            detail=translate("user_not_found", lang, user_id=user_id),
        )

    user = users_db[user_id]
    return UserResponse(
        user_id=user["user_id"],
        email=user["email"],
        first_name=user["first_name"],
        last_name=user["last_name"],
        street=user["street"],
        house_number=user.get("house_number"),
        postal_code=user["postal_code"],
        city=user["city"],
        address_validation=user["address_validation"],
    )


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    print("Starting Swiss Address API server...")
    print("Open http://localhost:8200/docs for interactive documentation")
    uvicorn.run(app, host="0.0.0.0", port=8200)
