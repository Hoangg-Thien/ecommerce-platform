class AIError(Exception):
    pass


class ProviderError(AIError):
    pass


class ProviderTimeout(ProviderError):
    pass


class ProviderRateLimit(ProviderError):
    def __init__(self, retry_after: float):
        super().__init__("Provider rate limit")
        self.retry_after = retry_after


class ToolError(AIError):
    pass
