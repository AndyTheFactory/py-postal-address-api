"""Exceptions raised by the postal-address-api package."""


class PostalAddressError(Exception):
    """Base exception for package errors.

    Attributes:
        status_code: HTTP status of the failed response, when there was one.
    """

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
