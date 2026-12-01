class ProductOrderError(Exception):
    """Base for checkout failures whose message is safe to show the buyer."""


class ProductUnavailableError(ProductOrderError):
    """A line names a product that is no longer on sale."""


class VariantUnavailableError(ProductOrderError):
    """A line names an option that is no longer offered."""


class OutOfStockError(ProductOrderError):
    """A line asks for more than the shop is holding."""
