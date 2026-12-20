"""Tariff files: the sales team uploads them as YAML."""
import yaml


def load_tariffs(text):
    """Return the price of each article, for example {"shipping": 4.9}."""
    data = yaml.safe_load(text) or {}
    return {str(name): float(price) for name, price in data.items()}
