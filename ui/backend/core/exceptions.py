class CineMatchError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class DatasetNotReadyError(CineMatchError):
    def __init__(self, message: str):
        super().__init__(message, status_code=500)


class ModelUnavailableError(CineMatchError):
    def __init__(self, message: str):
        super().__init__(message, status_code=503)


class ValidationDomainError(CineMatchError):
    def __init__(self, message: str):
        super().__init__(message, status_code=422)