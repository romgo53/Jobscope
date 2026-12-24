class LLMException(Exception):
    def __init__(self, message):
        self.message = message
        super().__init__(self.message)


class ModelFormatError(LLMException):
    def __init__(self, model: str):
        message = f"Unsupported model format {model}, expected <provider>:<model_name>"
        super().__init__(message)


class UnsupportedProviderException(LLMException):
    def __init__(self, provider: str):
        self.message = f"The provider: {provider}, is not supported"
        super().__init__(self.message)


class IncompleteResponseError(LLMException):
    def __init__(self, stop_reason: str | None):
        super().__init__(f"The model did not finish, stop_reason: {stop_reason}")
