"""Data adapters for EMR Discrepancy Attributor."""
from src.adapters.homepage_adapter import HomepageAdapter
from src.adapters.emr_adapter import EmrAdapter
from src.adapters.loader import DataLoader

__all__ = ["HomepageAdapter", "EmrAdapter", "DataLoader"]